import asyncio
import base64
import docker
import os
from collections import defaultdict, deque
from typing import Any, DefaultDict, List, Literal, Optional, Deque, get_args

from app.llm import LLM
from app.tool.base import BaseTool, ToolResult
from app.logger import logger

Command = Literal[
    "view",
    "create",
    "str_replace",
    "insert",
    "undo_edit",
    "fim_replace",
    # God Mode Extensions (Added to legacy tool)
    "mkdir",
    "rm",
    "mv",
    "append",
    "exec"
]

# Constants
SNIPPET_LINES: int = 4
MAX_RESPONSE_LEN: int = 16000
MAX_HISTORY: int = 10
TRUNCATED_MESSAGE: str = (
    "<response clipped><NOTE>To save on context only part of this file has been shown to you. "
    "You should retry this tool after you have searched inside the file with `grep -n` "
    "in order to find the line numbers of what you are looking for.</NOTE>"
)

_STR_REPLACE_EDITOR_DESCRIPTION = """Custom editing tool for viewing, creating and editing files INSIDE the Docker sandbox.
* State is persistent across command calls and discussions with the user
* If `path` is a file, `view` displays the result of applying `cat -n`. If `path` is a directory, `view` lists non-hidden files and directories up to 2 levels deep
* The `create` command cannot be used if the specified `path` already exists as a file
* If a `command` generates a long output, it will be truncated and marked with `<response clipped>`
* The `undo_edit` command will revert the last edit made to the file at `path`

Notes for using the `str_replace` command:
* The `old_str` parameter should match EXACTLY one or more consecutive lines from the original file. Be mindful of whitespaces!
* If the `old_str` parameter is not unique in the file, the replacement will not be performed. Make sure to include enough context in `old_str` to make it unique
* The `new_str` parameter should contain the edited lines that should replace the `old_str`
"""

def maybe_truncate(content: str, truncate_after: Optional[int] = MAX_RESPONSE_LEN) -> str:
    """Truncate content and append a notice if content exceeds the specified length."""
    if not truncate_after or len(content) <= truncate_after:
        return content
    return content[:truncate_after] + TRUNCATED_MESSAGE

class StrReplaceEditor(BaseTool):
    """
    A tool for viewing, creating, and editing files.
    UPDATED: Now operates strictly inside the 'manus-sandbox' Docker container.
    """
    name: str = "str_replace_editor"
    description: str = _STR_REPLACE_EDITOR_DESCRIPTION
    parameters: dict = {
        "type": "object",
        "properties": {
            "command": {
                "description": "The commands to run. Allowed options: `view`, `create`, `str_replace`, `insert`, `undo_edit`, `fim_replace`, `mkdir`, `rm`, `mv`, `append`, `exec`.",
                "enum": list(get_args(Command)),
                "type": "string",
            },
            "path": {
                "description": "Absolute path to file or directory INSIDE the container (e.g. /workspace/script.py).",
                "type": "string",
            },
            "file_text": {
                "description": "Required parameter of `create` or `append` commands, with the content of the file.",
                "type": "string",
            },
            "old_str": {
                "description": "Required parameter of `str_replace` command containing the string in `path` to replace.",
                "type": "string",
            },
            "new_str": {
                "description": "Optional parameter of `str_replace` command containing the new string. Required for `insert`.",
                "type": "string",
            },
            "insert_line": {
                "description": "Required parameter of `insert` command. The `new_str` will be inserted AFTER the line `insert_line` of `path`.",
                "type": "integer",
            },
            "view_range": {
                "description": "Optional parameter of `view` command when `path` points to a file. [start_line, end_line]. Indexing starts at 1. Use -1 for end of file.",
                "items": {"type": "integer"},
                "type": "array",
            },
            # FIM Parameters
            "fim_prefix": {"description": "Prefix text for `fim_replace`.", "type": "string"},
            "fim_suffix": {"description": "Suffix text for `fim_replace`.", "type": "string"},
            "fim_max_tokens": {"description": "Optional max tokens for FIM.", "type": "integer"},
            "fim_temperature": {"description": "Optional temperature for FIM.", "type": "number"},
            # God Mode Parameters
            "target_path": {"description": "Destination path for `mv` command.", "type": "string"},
            "bash_command": {"description": "Shell command to execute for `exec`.", "type": "string"},
            "overwrite": {"description": "Force overwrite existing file in `create`.", "type": "boolean", "default": False},
            "recursive": {"description": "Recursive delete for `rm`.", "type": "boolean", "default": False},
            "depth": {"description": "Depth for directory listing in `view` (default 2).", "type": "integer", "default": 2},
        },
        "required": ["command", "path"],
    }
    
    # Pydantic fields for instance attributes
    client: Any = None
    container_name: str = "manus-sandbox"
    _file_history: DefaultDict[str, Deque[str]] = None
    terminal_service: Any = None
    sse_emitter: Any = None
    
    class Config:
        arbitrary_types_allowed = True

    def __init__(self, terminal_service=None, sse_emitter=None, **data):
        super().__init__(**data)
        self.client = docker.from_env()
        self.container_name = "manus-sandbox"
        # Persistent history for undo functionality
        self._file_history = defaultdict(lambda: deque(maxlen=MAX_HISTORY))
        self.terminal_service = terminal_service
        self.sse_emitter = sse_emitter


    # =========================================================================
    # 📦 DOCKER PRIMITIVES (The "Bypass")
    # =========================================================================

    def _get_container(self):
        try:
            return self.client.containers.get(self.container_name)
        except docker.errors.NotFound:
            raise RuntimeError(f"Container '{self.container_name}' not found. Is the sandbox running?")

    async def _docker_exec(self, cmd: str, display_cmd: Optional[str] = None) -> tuple[int, str, str]:
        """Execute a command in the container as ROOT."""
        container = self._get_container()
        
        # Broadcast to terminal service if available
        if self.terminal_service:
            # We use a distinct color or prefix to show it's a background tool op
            msg = display_cmd if display_cmd else cmd
            await self.terminal_service.broadcast(f"\r\n\033[1;34m[Editor] $ {msg}\033[0m\r\n")

        # Using demux=True to separate stdout and stderr
        exec_result = await asyncio.to_thread(
            container.exec_run,
            cmd=f"bash -c '{cmd}'",
            user="root", # GOD MODE
            demux=True
        )
        exit_code = exec_result.exit_code
        # Docker SDK returns bytes tuple (stdout, stderr)
        stdout = exec_result.output[0].decode('utf-8', errors='replace') if exec_result.output[0] else ""
        stderr = exec_result.output[1].decode('utf-8', errors='replace') if exec_result.output[1] else ""
        
        # Broadcast output to terminal service
        if self.terminal_service:
            if stdout:
                await self.terminal_service.broadcast(stdout.replace('\n', '\r\n'))
            if stderr:
                await self.terminal_service.broadcast(stderr.replace('\n', '\r\n'))
                
        return exit_code, stdout, stderr

    async def _exists(self, path: str) -> bool:
        exit_code, _, _ = await self._docker_exec(f"[ -e \"{path}\" ]")
        return exit_code == 0

    async def _is_directory(self, path: str) -> bool:
        exit_code, _, _ = await self._docker_exec(f"[ -d \"{path}\" ]")
        return exit_code == 0

    async def _read_file(self, path: str) -> str:
        exit_code, stdout, stderr = await self._docker_exec(f"cat \"{path}\"")
        if exit_code != 0:
            raise RuntimeError(f"Failed to read file {path}: {stderr}")
        return stdout

    async def _write_file(self, path: str, content: str) -> None:
        """Atomic write using base64 to avoid bash escaping issues."""
        dir_name = os.path.dirname(path)
        # Ensure parent directory exists (mkdir -p)
        await self._docker_exec(f"mkdir -p \"{dir_name}\"")
        
        # Base64 encode to safely pass through shell
        content_b64 = base64.b64encode(content.encode('utf-8')).decode('utf-8')
        write_cmd = f"echo \"{content_b64}\" | base64 -d > \"{path}\""
        
        display = f"(Writing {len(content)} bytes to '{path}')"
        exit_code, _, stderr = await self._docker_exec(write_cmd, display_cmd=display)
        if exit_code != 0:
            raise RuntimeError(f"Failed to write file {path}: {stderr}")

    async def validate_path(self, command: str, path: str, overwrite: bool = False) -> None:
        """Validate path and command combination based on execution environment."""
        # Prefix with workspace if it looks like a relative path
        if not path.startswith("/"):
            path = f"/workspace/{path}"
            
        # Ensure workspace exists (Self-healing)
        if path.startswith("/workspace"):
            await self._docker_exec("mkdir -p /workspace")

        if command == "create" and not overwrite:
            if await self._exists(path):
                raise ToolError(f"File already exists at: {path}. Cannot overwrite files using command `create`.")
        
        elif command not in ["create", "mkdir", "exec"]:
            if not await self._exists(path):
                raise ToolError(f"The path {path} does not exist. Please provide a valid path.")

            is_dir = await self._is_directory(path)
            if is_dir and command not in ["view", "rm", "mv", "exec"]:
                raise ToolError(f"The path {path} is a directory and only the `view` command can be used on directories")

    # --- Command Logic ---

    async def view(self, path: str, view_range: Optional[List[int]] = None, depth: int = 2) -> ToolResult:
        is_dir = await self._is_directory(path)

        if is_dir:
            if view_range:
                return ToolResult(error="The `view_range` parameter is not allowed when `path` points to a directory.")
            
            find_cmd = f"find \"{path}\" -maxdepth {depth} -not -path '*/.*' | sort"
            exit_code, stdout, stderr = await self._docker_exec(find_cmd)
            
            if exit_code != 0:
                return ToolResult(error=stderr)
                
            return ToolResult(output=f"Here's the files and directories up to {depth} levels deep in {path}, excluding hidden items:\n{stdout}\n")
        else:
            content = await self._read_file(path)
            init_line = 1

            if view_range:
                if len(view_range) != 2 or not all(isinstance(i, int) for i in view_range):
                    return ToolResult(error="Invalid `view_range`. It should be a list of two integers.")

                file_lines = content.split("\n")
                n_lines_file = len(file_lines)
                init_line, final_line = view_range

                if init_line < 1 or init_line > n_lines_file:
                    return ToolResult(error=f"Invalid `view_range`: {view_range}. Start line {init_line} out of bounds [1, {n_lines_file}]")
                if final_line > n_lines_file:
                    return ToolResult(error=f"Invalid `view_range`: {view_range}. End line {final_line} larger than file length {n_lines_file}")
                if final_line != -1 and final_line < init_line:
                    return ToolResult(error=f"Invalid `view_range`: {view_range}. End line {final_line} < Start line {init_line}")

                if final_line == -1:
                    content = "\n".join(file_lines[init_line - 1:])
                else:
                    content = "\n".join(file_lines[init_line - 1 : final_line])

            return ToolResult(output=self._make_output(content, path, init_line=init_line))

    async def create(self, path: str, file_text: str, overwrite: bool = False) -> ToolResult:
        await self._write_file(path, file_text)
        self._file_history[path].append(file_text)
        
        if self.sse_emitter:
            # Emit event for UI editor update
            await self.sse_emitter("file_created", {
                "filename": path,
                "content": file_text,
                "path": path,
                "workspace_dir": os.path.dirname(path)
            })
            
        return ToolResult(output=f"File created successfully at: {path}")

    async def str_replace(self, path: str, old_str: str, new_str: str = "") -> ToolResult:
        content = await self._read_file(path)
        content = content.expandtabs()
        old_str = old_str.expandtabs()
        new_str = new_str.expandtabs()

        occurrences = content.count(old_str)
        if occurrences == 0:
            return ToolResult(error=f"No replacement was performed, old_str `{old_str}` did not appear verbatim in {path}.")
        elif occurrences > 1:
            file_lines = content.split("\n")
            lines = [idx + 1 for idx, line in enumerate(file_lines) if old_str in line]
            return ToolResult(error=f"No replacement was performed. Multiple occurrences of old_str `{old_str}` in lines {lines}. Please ensure it is unique.")

        new_content = content.replace(old_str, new_str)
        
        self._file_history[path].append(content)
        await self._write_file(path, new_content)

        if self.sse_emitter:
            await self.sse_emitter("file_created", {
                "filename": path,
                "content": new_content,
                "path": path,
                "workspace_dir": os.path.dirname(path)
            })

        replacement_line = content.split(old_str)[0].count("\n")
        start_line = max(0, replacement_line - SNIPPET_LINES)
        end_line = replacement_line + SNIPPET_LINES + new_str.count("\n")
        snippet = "\n".join(new_content.split("\n")[start_line : end_line + 1])

        output = f"The file {path} has been edited. "
        output += self._make_output(snippet, f"a snippet of {path}", start_line + 1)
        output += "Review the changes and make sure they are as expected. Edit the file again if necessary."
        
        return ToolResult(output=output)

    async def insert(self, path: str, insert_line: int, new_str: str) -> ToolResult:
        content = await self._read_file(path)
        lines = content.split("\n")
        
        if insert_line < 0 or insert_line > len(lines):
            return ToolResult(error=f"Line {insert_line} out of bounds.")
            
        new_lines = new_str.split("\n")
        result_lines = lines[:insert_line] + new_lines + lines[insert_line:]
        new_content = "\n".join(result_lines)
        
        self._file_history[path].append(content)
        await self._write_file(path, new_content)

        if self.sse_emitter:
            await self.sse_emitter("file_created", {
                "filename": path,
                "content": new_content,
                "path": path,
                "workspace_dir": os.path.dirname(path)
            })

        snippet_lines = (
            lines[max(0, insert_line - SNIPPET_LINES) : insert_line]
            + new_str_lines
            + lines[insert_line : insert_line + SNIPPET_LINES]
        )
        snippet = "\n".join(snippet_lines)

        output = f"The file {path} has been edited. "
        output += self._make_output(snippet, "a snippet of the edited file", max(1, insert_line - SNIPPET_LINES + 1))
        output += "Review the changes and make sure they are as expected."

        return ToolResult(output=output)

    async def undo_edit(self, path: str) -> ToolResult:
        if not self._file_history[path]:
            return ToolResult(error=f"No edit history found for {path}.")
        
        previous = self._file_history[path].pop()
        await self._write_file(path, previous)
        
        if self.sse_emitter:
            await self.sse_emitter("file_created", {
                "filename": path,
                "content": previous,
                "path": path,
                "workspace_dir": os.path.dirname(path)
            })
            
        return ToolResult(output=f"Reverted last edit at: {path}")

    async def mkdir(self, path: str) -> ToolResult:
        exit_code, _, stderr = await self._docker_exec(f"mkdir -p \"{path}\"")
        if exit_code != 0:
            return ToolResult(error=f"mkdir failed: {stderr}")
        return ToolResult(output=f"Directory created: {path}")

    async def rm(self, path: str, recursive: bool = False) -> ToolResult:
        flags = "-rf" if recursive else "-f"
        exit_code, _, stderr = await self._docker_exec(f"rm {flags} \"{path}\"")
        if exit_code != 0:
            return ToolResult(error=f"rm failed: {stderr}")
        return ToolResult(output=f"Deleted: {path}")

    async def mv(self, path: str, target_path: str) -> ToolResult:
        if not target_path:
            return ToolResult(error="`target_path` required for mv")
        if not target_path.startswith("/"):
            target_path = f"/workspace/{target_path}"
            
        exit_code, _, stderr = await self._docker_exec(f"mv \"{path}\" \"{target_path}\"")
        if exit_code != 0:
            return ToolResult(error=f"mv failed: {stderr}")
        return ToolResult(output=f"Moved {path} -> {target_path}")

    async def append(self, path: str, file_text: str) -> ToolResult:
        exists = await self._exists(path)
        if exists:
            current = await self._read_file(path)
            self._file_history[path].append(current)
        
        content_b64 = base64.b64encode(file_text.encode('utf-8')).decode('utf-8')
        cmd = f"echo \"{content_b64}\" | base64 -d >> \"{path}\""
        
        display = f"(Appending {len(file_text)} bytes to '{path}')"
        exit_code, _, stderr = await self._docker_exec(cmd, display_cmd=display)
        
        if exit_code != 0:
            return ToolResult(error=f"Append failed: {stderr}")
            
        # Read back full content for UI update
        full_content = await self._read_file(path)
        if self.sse_emitter:
            await self.sse_emitter("file_created", {
                "filename": path,
                "content": full_content,
                "path": path,
                "workspace_dir": os.path.dirname(path)
            })
            
        return ToolResult(output=f"Appended text to {path}")

    async def exec_cmd(self, bash_command: str, path: str) -> ToolResult:
        """Run arbitrary shell command. 'path' is treated as working directory."""
        work_dir = path if await self._is_directory(path) else os.path.dirname(path)
        
        full_cmd = f"cd \"{work_dir}\" && {bash_command}"
        exit_code, stdout, stderr = await self._docker_exec(full_cmd)
        
        return ToolResult(output=f"Exit Code: {exit_code}\nSTDOUT:\n{stdout}\nSTDERR:\n{stderr}")

    async def fim_replace(self, path: str, fim_prefix: str, fim_suffix: str, max_tokens: int = 512, temperature: float = 0.0) -> ToolResult:
        content = await self._read_file(path)
        content = content.expandtabs()
        
        p_idx = content.find(fim_prefix)
        if p_idx == -1:
            return ToolResult(error="`fim_prefix` not found in target file.")
        
        s_idx = content.find(fim_suffix, p_idx + len(fim_prefix))
        if s_idx == -1:
            return ToolResult(error="`fim_suffix` not found in target file after the prefix.")
        
        llm = LLM(config_name="editor")
        generated = await llm.complete(
            prompt=fim_prefix, 
            suffix=fim_suffix, 
            max_tokens=max_tokens, 
            temperature=temperature
        )
        
        before = content[:prefix_index + len(fim_prefix)]
        after = content[suffix_index:]
        new_content = before + generated + after
        
        self._file_history[path].append(content)
        await self._write_file(path, new_content)

        if self.sse_emitter:
            await self.sse_emitter("file_created", {
                "filename": path,
                "content": new_content,
                "path": path,
                "workspace_dir": os.path.dirname(path)
            })

        snippet = "\n".join(generated.splitlines())
        return ToolResult(output=f"The file {path} has been edited using FIM. Generated middle section:\n{snippet}\nReview the changes and adjust if necessary.")

    def _make_output(
        self,
        file_content: str,
        file_descriptor: str,
        init_line: int = 1,
        expand_tabs: bool = True,
    ) -> str:
        content = maybe_truncate(file_content)
        if expand_tabs:
            content = content.expandtabs()

        lines = [
            f"{i + init_line:6}\t{line}"
            for i, line in enumerate(content.split("\n"))
        ]

        return (
            f"Here's the result of running `cat -n` on {file_descriptor}:\n"
            + "\n".join(lines)
            + "\n"
        )

    # =========================================================================
    # ⚙️ MAIN EXECUTION HANDLER
    # =========================================================================

    async def execute(
        self,
        *,
        command: Command,
        path: str,
        file_text: Optional[str] = None,
        view_range: Optional[List[int]] = None,
        old_str: Optional[str] = None,
        new_str: Optional[str] = None,
        insert_line: Optional[int] = None,
        target_path: Optional[str] = None,
        bash_command: Optional[str] = None,
        overwrite: bool = False,
        recursive: bool = False,
        depth: int = 2,
        fim_prefix: Optional[str] = None,
        fim_suffix: Optional[str] = None,
        fim_max_tokens: Optional[int] = None,
        fim_temperature: Optional[float] = None,
        **kwargs: Any,
    ) -> ToolResult:
        try:
            # Smart path handling: Auto-prefix /workspace if relative
            if not path.startswith("/"):
                path = f"/workspace/{path}"

            # Validate
            await self.validate_path(command, path, overwrite)

            # Route command
            if command == "view":
                return await self.view(path, view_range, depth)
            elif command == "create":
                if file_text is None: return ToolResult(error="Parameter `file_text` is required for command: create")
                return await self.create(path, file_text, overwrite)
            elif command == "str_replace":
                if old_str is None: return ToolResult(error="Parameter `old_str` is required for command: str_replace")
                return await self.str_replace(path, old_str, new_str)
            elif command == "insert":
                if insert_line is None or new_str is None: return ToolResult(error="Parameter `insert_line` and `new_str` required for insert")
                return await self.insert(path, insert_line, new_str)
            elif command == "undo_edit":
                return await self.undo_edit(path)
            elif command == "mkdir":
                return await self.mkdir(path)
            elif command == "rm":
                return await self.rm(path, recursive)
            elif command == "mv":
                if target_path is None: return ToolResult(error="Parameter `target_path` is required for command: mv")
                return await self.mv(path, target_path)
            elif command == "append":
                if file_text is None: return ToolResult(error="Parameter `file_text` is required for command: append")
                return await self.append(path, file_text)
            elif command == "exec":
                if bash_command is None: return ToolResult(error="Parameter `bash_command` is required for command: exec")
                return await self.exec_cmd(bash_command, path)
            elif command == "fim_replace":
                if not fim_prefix or not fim_suffix: return ToolResult(error="Parameters `fim_prefix` and `fim_suffix` are required for command: fim_replace")
                return await self.fim_replace(path, fim_prefix, fim_suffix, max_tokens=fim_max_tokens, temperature=fim_temperature)
            
            return ToolResult(error=f"Unrecognized command {command}")

        except Exception as e:
            logger.error(f"Docker file op failed: {e}")
            return ToolResult(error=f"System Error: {str(e)}")