import ast, asyncio, tempfile, os, json, re

async def validate(code: str, task: str = "", test_file: str = "") -> dict:
    issues = []
    details = {}
    
    try:
        ast.parse(code)
        details["syntax"] = "OK"
    except SyntaxError as e:
        return {"passed": False, "issues": f"Error de sintaxis: {str(e)}", "score": 0.0, "details": {"syntax": str(e)}}
    
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            f.flush()
            temp_path = f.name
        
        proc = await asyncio.create_subprocess_exec(
            'pylint', temp_path, '--output-format=json', '--disable=C0114,C0115,C0116',
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await proc.communicate()
        
        if stdout:
            try:
                pylint_results = json.loads(stdout.decode())
                if pylint_results:
                    for issue in pylint_results:
                        if issue.get('type') in ['error', 'fatal']:
                            issues.append(f"[{issue.get('symbol', '?')}] {issue.get('message', '')}")
            except json.JSONDecodeError:
                pass
        
        os.unlink(temp_path)
    except FileNotFoundError:
        pass
    
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
            f.write(code)
            f.flush()
            temp_path = f.name
        
        proc = await asyncio.create_subprocess_exec(
            'bandit', temp_path, '-f', 'json', '-ll',
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await proc.communicate()
        
        if stdout:
            try:
                bandit_results = json.loads(stdout.decode())
                if bandit_results.get('results'):
                    for issue in bandit_results['results']:
                        severity = issue.get('issue_severity', 'low')
                        if severity in ['high', 'medium']:
                            issues.append(f"[SEGURIDAD-{severity}] {issue.get('issue_text', '')}")
            except json.JSONDecodeError:
                pass
        
        os.unlink(temp_path)
    except FileNotFoundError:
        pass
    
    if test_file and os.path.exists(test_file):
        try:
            proc = await asyncio.create_subprocess_exec(
                'python', '-m', 'pytest', test_file, '-v', '--tb=short',
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=30)
            test_output = stdout.decode()
            
            if proc.returncode != 0:
                failed_tests = re.findall(r'FAILED\s+(.*?)\n', test_output)
                if failed_tests:
                    issues.append(f"Tests fallidos: {', '.join(failed_tests[:3])}")
                else:
                    issues.append(f"Tests fallaron (returncode={proc.returncode})")
        except asyncio.TimeoutError:
            issues.append("Timeout: los tests tardaron más de 30 segundos")
        except FileNotFoundError:
            pass
        except Exception:
            pass
    
    lines = code.split('\n')
    
    if 'subprocess.run' in code and 'import subprocess' not in code:
        issues.append("Falta 'import subprocess'")
    if 'json.load' in code and 'import json' not in code:
        issues.append("Falta 'import json'")
    if 'sys.argv' in code and 'import sys' not in code:
        issues.append("Falta 'import sys'")
    if 'os.path' in code and 'import os' not in code:
        issues.append("Falta 'import os'")
    
    has_functions = bool(re.search(r'^def \w+', code, re.MULTILINE))
    has_main_block = "if __name__" in code
    uses_argv_directly = "len(sys.argv)" in code or "sys.argv[" in code
    if has_functions and not has_main_block and not uses_argv_directly:
        issues.append("Falta bloque 'if __name__ == \"__main__\"'")
    
    total_checks = len(issues)
    score = max(0, 100 - (total_checks * 15))
    passed = len(issues) == 0
    
    return {"passed": passed, "issues": "; ".join(issues) if issues else "", "score": score, "details": details}
