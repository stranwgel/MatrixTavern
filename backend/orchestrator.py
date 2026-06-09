import operator, os, json, asyncio, re, time
from typing import TypedDict, Annotated, Literal
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from agents.thinker import analyze as thinker_analyze
from agents.director import get_plan
from agents.programmer import execute as programmer_execute
from agents.tester import execute as tester_execute
from agents.validator import validate
from agents.reviewer import review as reviewer_review
from agents.curator import curate_success, curate_failure
from agents.base_agent import write_file, read_file
from memory import (
    store_work_memory, retrieve_work_memories,
    store_error_knowledge, retrieve_error_knowledge,
    store_success_knowledge, retrieve_success_knowledge,
    store_meta_prompt, retrieve_meta_prompt
)

WORKSPACE_DEV = os.path.expanduser("~/MegaProyecto/agent_workspace")
WORKSPACE_MARKETING = os.path.expanduser("~/MegaProyecto/marketing_workspace")
PROJECT_ID = "default_project"
COMMAND_TIMEOUT = 20

class WorkflowState(TypedDict):
    task: str
    mode: str
    workspace: str
    map_path: str
    gdd_path: str
    workspace_map: str
    gdd: str
    error_text: str
    success_text: str
    previous_attempts_text: str
    thinker_analysis: str
    plan: dict
    steps: list
    step_index: int
    last_code_file: str
    last_code: str
    failure_count: int
    max_steps: int
    messages: Annotated[list, operator.add]

memory = MemorySaver()

def get_workspace_file_list(workspace: str) -> list:
    files = []
    for root, dirs, filenames in os.walk(workspace):
        for f in filenames:
            rel = os.path.relpath(os.path.join(root, f), workspace)
            files.append(rel)
    return files

def sanitize_command(cmd):
    if isinstance(cmd, list):
        return " && ".join([str(c).strip() for c in cmd])
    cmd = str(cmd).strip() if cmd else ""
    if cmd.endswith("|"):
        cmd = cmd[:-1].strip()
    cmd = cmd.rstrip()
    return cmd

def simplify_interactive_command(cmd):
    if "python" in cmd and ".py" in cmd and "echo" not in cmd and "|" not in cmd:
        return f"echo -e '5\\n12\\n8' | {cmd}"
    return cmd

async def run_command_with_timeout(command: str, timeout: int = COMMAND_TIMEOUT):
    workspace = WORKSPACE_DEV
    try:
        proc = await asyncio.create_subprocess_shell(
            command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, cwd=workspace
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            return {
                "returncode": proc.returncode,
                "stdout": stdout.decode(),
                "stderr": stderr.decode()
            }
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            return {"returncode": -1, "stdout": "", "stderr": f"Timeout tras {timeout}s"}
    except Exception as e:
        return {"returncode": -1, "stdout": "", "stderr": str(e)}

async def node_init(state: WorkflowState) -> WorkflowState:
    if state.get("mode") == "marketing":
        workspace = WORKSPACE_MARKETING
        map_file = "marketing_map.json"
        gdd_file = "brand_strategy.md"
    else:
        workspace = WORKSPACE_DEV
        map_file = "workspace_map.json"
        gdd_file = "game_design_document.md"
    map_path = os.path.join(workspace, map_file)
    gdd_path = os.path.join(workspace, gdd_file)
    return {
        **state,
        "workspace": workspace,
        "map_path": map_path,
        "gdd_path": gdd_path,
        "workspace_map": open(map_path).read() if os.path.exists(map_path) else "{}",
        "gdd": open(gdd_path).read() if os.path.exists(gdd_path) else "",
        "step_index": 0,
        "failure_count": 0,
        "max_steps": 20,
        "messages": []
    }

async def node_analyze(state: WorkflowState) -> WorkflowState:
    error_memories = retrieve_error_knowledge(PROJECT_ID, state["task"], n_results=3)
    error_text = "\n".join([f"- {m}" for m in error_memories]) if error_memories else ""
    success_memories = retrieve_success_knowledge(PROJECT_ID, state["task"], n_results=3)
    success_text = "\n".join([f"- {m}" for m in success_memories]) if success_memories else ""
    previous_attempts = retrieve_work_memories(PROJECT_ID, state["task"], n_results=5)
    previous_attempts_text = "\n".join([f"- {m}" for m in previous_attempts]) if previous_attempts else ""
    workspace_files = get_workspace_file_list(state["workspace"])
    analysis = await thinker_analyze(state["task"], state["workspace_map"], state["gdd"],
                                     error_text, success_text, workspace_files)
    return {
        **state,
        "error_text": error_text,
        "success_text": success_text,
        "previous_attempts_text": previous_attempts_text,
        "thinker_analysis": analysis,
        "messages": state.get("messages", []) + [{"type": "status", "message": f"📊 {analysis[:150]}..."}]
    }

async def node_plan(state: WorkflowState) -> WorkflowState:
    plan = await get_plan(state["task"], state["workspace_map"], state["gdd"],
                          state["thinker_analysis"], state["previous_attempts_text"])
    if plan.get("action") == "plan":
        for s in plan.get("steps", []):
            if "command" in s:
                s["command"] = sanitize_command(s["command"])
                s["command"] = simplify_interactive_command(s["command"])
    return {
        **state,
        "plan": plan,
        "steps": plan.get("steps", []),
        "messages": state.get("messages", []) + [{"type": "plan", "data": plan}]
    }

async def node_execute_step(state: WorkflowState) -> WorkflowState:
    step_index = state.get("step_index", 0)
    steps = state.get("steps", [])
    if step_index >= len(steps):
        return state
    step = steps[step_index]
    agent_type = step.get("agent")
    task_desc = step.get("task", "")
    cmd = step.get("command", "")
    mode = state.get("mode", "dev")
    messages = state.get("messages", [])
    last_code_file = state.get("last_code_file", "")
    last_code = state.get("last_code", "")
    workspace = state.get("workspace", WORKSPACE_DEV)

    if agent_type == "programmer" or (mode == "marketing" and agent_type == "programmer"):
        actual_agent = "content_manager" if mode == "marketing" else "programmer"
        messages.append({"type": "status", "message": f"💻 {actual_agent}: {task_desc}"})
        files = step.get("files", [])
        files_content = {f: (read_file(os.path.join(workspace, f)) if os.path.exists(os.path.join(workspace, f)) else "") for f in files}
        if mode == "marketing":
            from agents.content_manager import execute as cm_execute
            res = await cm_execute(task_desc, files_content)
        else:
            res = await programmer_execute(task_desc, files_content)
        messages.append({"type": "programmer_result", "data": res})
        if res.get("action") == "write_file":
            last_code_file = res["file"]
            last_code = res.get("content", "")
        return {**state, "step_index": step_index + 1, "last_code_file": last_code_file, "last_code": last_code, "messages": messages}

    elif agent_type == "tester" or (mode == "marketing" and agent_type == "tester"):
        actual_agent = "ads_manager" if mode == "marketing" else "tester"
        messages.append({"type": "status", "message": f"🔧 {actual_agent}: {task_desc}"})
        if mode == "marketing":
            from agents.ads_manager import execute as ads_execute
            res = await ads_execute(task_desc, {})
            messages.append({"type": "tester_plan", "data": res})
            return {**state, "step_index": step_index + 1, "messages": messages}
        test_plan = await tester_execute(task_desc, state["workspace_map"], cmd, get_workspace_file_list(workspace))
        messages.append({"type": "tester_plan", "data": test_plan})
        if test_plan.get("action") == "prepare_file":
            fname = test_plan["file"]
            write_file(os.path.join(workspace, fname), test_plan.get("content", ""))
            messages.append({"type": "status", "message": f"📝 Tester creó: {fname}"})
        elif test_plan.get("action") == "run_command":
            cmd_to_run = test_plan.get("command", cmd)
            result = await run_command_with_timeout(cmd_to_run)
            if result["returncode"] != 0 and "FileNotFoundError" in result.get("stderr", ""):
                missing_file = "datos.txt"
                match = re.search(r"No such file or directory: '([^']+)'", result["stderr"])
                if match:
                    missing_file = os.path.basename(match.group(1))
                messages.append({"type": "status", "message": f"📝 Auto-creando archivo faltante '{missing_file}'..."})
                write_file(os.path.join(workspace, missing_file), "5\n12\n8\n")
                result = await run_command_with_timeout(cmd_to_run)
            messages.append({"type": "command_output", "data": result})
            if result["returncode"] == 0 and last_code:
                messages.append({"type": "status", "message": "🔍 Validador analizando código..."})
                val_result = await validate(last_code, task_desc)
                messages.append({"type": "programmer_result", "data": val_result})
                if val_result.get("passed", True):
                    review = await reviewer_review(
                        last_code, task_desc, state["gdd"],
                        plan=json.dumps(state.get("plan", {})),
                        test_results=f"STDOUT: {result['stdout']}\nSTDERR: {result['stderr']}"
                    )
                    messages.append({"type": "programmer_result", "data": review})
                    if review.get("action") == "approved":
                        store_success_knowledge(PROJECT_ID, task_desc, last_code[:200])
                        messages.append({"type": "status", "message": "✅ Código validado, probado y aprobado."})
        return {**state, "step_index": step_index + 1, "messages": messages}

    elif agent_type == "analytics_manager":
        messages.append({"type": "status", "message": f"📊 Analytics Manager: {task_desc}"})
        from agents.analytics_manager import execute as analytics_execute
        res = await analytics_execute(task_desc, {})
        messages.append({"type": "programmer_result", "data": res})
        return {**state, "step_index": step_index + 1, "messages": messages}

    elif agent_type == "project_manager":
        messages.append({"type": "status", "message": f"📋 Project Manager: {task_desc}"})
        from agents.project_manager import execute as pm_execute
        res = await pm_execute(task_desc, {})
        messages.append({"type": "programmer_result", "data": res})
        return {**state, "step_index": step_index + 1, "messages": messages}

    return {**state, "step_index": step_index + 1}

def should_continue(state: WorkflowState) -> Literal["analyze", "execute_step", "end"]:
    if state.get("plan", {}).get("action") == "chat":
        return "end"
    step_index = state.get("step_index", 0)
    steps = state.get("steps", [])
    
    # Si ya se ejecutaron todos los pasos, terminar
    if step_index >= len(steps):
        return "end"
    
    # Seguir ejecutando el siguiente paso, sin replanificar
    return "execute_step"

def build_workflow():
    workflow = StateGraph(WorkflowState)
    workflow.add_node("init", node_init)
    workflow.add_node("analyze", node_analyze)
    workflow.add_node("plan", node_plan)
    workflow.add_node("execute_step", node_execute_step)
    workflow.set_entry_point("init")
    workflow.add_edge("init", "analyze")
    workflow.add_edge("analyze", "plan")
    workflow.add_edge("plan", "execute_step")
    workflow.add_conditional_edges(
        "execute_step", should_continue,
        {"analyze": "analyze", "execute_step": "execute_step", "end": END}
    )
    return workflow.compile(checkpointer=memory)

async def run_workflow(task: str, cancel_event: asyncio.Event, mode: str = "dev"):
    app = build_workflow()
    thread_id = f"matrix_tavern_{int(time.time())}"
    initial_state = {
        "task": task,
        "mode": mode,
        "workspace": WORKSPACE_DEV,
        "map_path": "", "gdd_path": "", "workspace_map": "", "gdd": "",
        "error_text": "", "success_text": "", "previous_attempts_text": "",
        "thinker_analysis": "", "plan": {}, "steps": [],
        "step_index": 0, "last_code_file": "", "last_code": "",
        "failure_count": 0, "max_steps": 20, "messages": []
    }
    async for event in app.astream(initial_state, {"configurable": {"thread_id": thread_id}}):
        if cancel_event.is_set():
            yield {"type": "stopped"}
            return
        for node_name, node_output in event.items():
            if node_name == "execute_step" and "messages" in node_output:
                for msg in node_output["messages"]:
                    yield msg
            elif node_name == "plan" and "plan" in node_output:
                yield {"type": "plan", "data": node_output["plan"]}
            elif node_name == "analyze" and "messages" in node_output:
                for msg in node_output["messages"]:
                    yield msg
    yield {"type": "done"}
