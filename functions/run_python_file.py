import os
import subprocess
from google.genai import types

schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Runs a python file",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="File path to the python file to run, relative to the working directory (default is the working directory itself)",
            ),
            "args": types.Schema(
                type=types.Type.ARRAY,
                description="Arguments to the command, which is structured as 'python <file_path> *args (default is None)",
                items=types.Schema(type=types.Type.STRING),
            ),
        },
    ),
)


def run_python_file(
    working_directory: str, file_path: str, args: list[str] | None = None
) -> str:
    try:
        working_dir_abs = os.path.abspath(working_directory)
        target_path = os.path.normpath(os.path.join(working_dir_abs, file_path))
        if not os.path.isfile(target_path):
            return f'Error: "{file_path}" does not exist or is not a regular file'
        if not target_path.endswith(".py"):
            return f'Error: "{file_path}" is not a Python file'
        valid_target_path = (
            os.path.commonpath([working_dir_abs, target_path]) == working_dir_abs)
        if not valid_target_path:
            return (f'Error: Cannot execute "{file_path}" as it is outside '
                    'the permitted working directory')
    except Exception as e:
        return f"Error: {e}"
    
    try:
        command = ["python", target_path]
        if args is not None:
            command.extend(args)
        sp = subprocess.run(command, cwd=working_dir_abs,
                            capture_output=True, text=True, timeout=30)
        returncode_msg = ""
        if sp.returncode != 0:
            returncode_msg = f"Process exited with code {sp.returncode}\n"
        if sp.stdout is None and sp.stderr is None:
            return returncode_msg + "No output produced"
        else:
            return returncode_msg + f"STDOUT: {sp.stdout}\nSTDERR: {sp.stderr}"
    except Exception as e:
        return f"Error: executing Python file: {e}"