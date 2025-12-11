import os
from langchain_core.tools import tool

@tool
def multiply(a: int, b: int) -> int:
    """Multiply two integers. Useful for doing math."""
    return a * b

@tool
def list_files(directory: str = ".") -> str:
    """
    List files in the specified directory. 
    If no directory is provided, lists files in the current directory.
    """
    try:
        # Security check: prevent accessing sensitive directories (basic example)
        if ".." in directory or directory.startswith("/"):
             return "Error: Access to parent directories is restricted for safety."
        
        files = os.listdir(directory)
        return f"Files in '{directory}': {', '.join(files)}"
    except Exception as e:
        return f"Error listing files: {str(e)}"

@tool
def read_file(filepath: str) -> str:
    """
    Read the contents of a file. 
    Provide the relative path to the file (e.g., 'README.md').
    """
    try:
        if ".." in filepath or filepath.startswith("/"):
             return "Error: Access to parent directories is restricted."
             
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {str(e)}"
