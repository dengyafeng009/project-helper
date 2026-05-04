import os
from typing import AsyncIterator, Optional

from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain.tools import tool
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage

from config import NEWAPI_API_KEY, NEWAPI_BASE_URL, NEWAPI_MODEL
from github_clone import read_file


def _make_tools(repo_path):
    """Create tools bound to a specific repo path."""

    @tool
    def read_source_file(filepath: str) -> str:
        """Read the contents of a file in the project. Use this when you need to see the actual source code of a specific file.

        Args:
            filepath: Relative path to the file within the project (e.g., 'src/main.py', 'README.md')
        """
        return read_file(repo_path, filepath)

    @tool
    def search_code(pattern: str) -> str:
        """Search for a text pattern in all source files of the project using grep. Use this to find where a function, class, variable, or concept is defined or used.

        Args:
            pattern: Text or regex pattern to search for (e.g., 'def main', 'class User', 'import os')
        """
        import subprocess
        try:
            result = subprocess.run(
                ["grep", "-rn", "--include=*.py", "--include=*.js", "--include=*.ts",
                 "--include=*.jsx", "--include=*.tsx", "--include=*.vue", "--include=*.go",
                 "--include=*.rs", "--include=*.java", "--include=*.rb", "--include=*.c",
                 "--include=*.cpp", "--include=*.h", "--include=*.swift", "--include=*.kt",
                 "--include=*.json", "--include=*.yaml", "--include=*.yml", "--include=*.toml",
                 "--include=*.md", "--include=*.html", "--include=*.css", "--include=*.sql",
                 "--include=*.sh", "--include=*.xml",
                 pattern, str(repo_path)],
                capture_output=True, text=True, timeout=10
            )
            output = result.stdout.strip()
            if not output:
                return f"No matches found for '{pattern}'"
            lines = output.split("\n")[:50]
            return "\n".join(lines)
        except subprocess.TimeoutExpired:
            return f"Search timed out for pattern '{pattern}'"
        except Exception as e:
            return f"Search error: {e}"

    @tool
    def list_directory(path: str = "") -> str:
        """List files and subdirectories in a directory of the project. Use this to explore the project structure.

        Args:
            path: Relative directory path within the project. Use empty string for root.
        """
        full_path = os.path.join(repo_path, path) if path else repo_path
        if not os.path.isdir(full_path):
            return f"Error: '{path}' is not a directory"
        try:
            items = sorted(os.listdir(full_path))
            lines = []
            for item in items:
                if item.startswith("."):
                    continue
                item_path = os.path.join(full_path, item)
                suffix = "/" if os.path.isdir(item_path) else ""
                try:
                    size = os.path.getsize(item_path) if os.path.isfile(item_path) else 0
                    size_str = f" ({size:,} bytes)" if size > 0 else ""
                except OSError:
                    size_str = ""
                lines.append(f"  {item}{suffix}{size_str}")
            return "\n".join(lines) if lines else "(empty directory)"
        except Exception as e:
            return f"Error listing directory: {e}"

    return [read_source_file, search_code, list_directory]


async def answer_question(repo_path, repo_name: str, question: str,
                          history: Optional[list[dict]] = None) -> AsyncIterator[str]:
    """Stream an answer to a question about the project code."""
    tools = _make_tools(repo_path)

    llm = ChatOpenAI(
        model=NEWAPI_MODEL,
        api_key=NEWAPI_API_KEY,
        base_url=NEWAPI_BASE_URL,
        temperature=0.1,
        max_tokens=3000,
        streaming=True,
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", f"""你是一位资深代码专家，正在帮助用户理解一个名为「{repo_name}」的开源项目。
你的任务是根据项目源码回答用户的问题。

重要规则：
1. 必须使用提供的工具（read_source_file, search_code, list_directory）来查找代码
2. 不要猜测，一定要实际读取文件后再回答
3. 回答要通俗易懂，用简单的语言解释技术概念
4. 引用代码时说明具体文件名
5. 如果项目中没有相关信息，诚实告知
6. 用中文回答"""),
        MessagesPlaceholder(variable_name="chat_history", optional=True),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    agent = create_tool_calling_agent(llm, tools, prompt)
    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=False,
        handle_parsing_errors=True,
        max_iterations=10,
    )

    chat_history = []
    if history:
        for h in history:
            if h.get("role") == "user":
                chat_history.append(HumanMessage(content=h["content"]))
            elif h.get("role") == "assistant":
                chat_history.append(AIMessage(content=h["content"]))

    async for event in executor.astream_events(
        {"input": question, "chat_history": chat_history},
        version="v1",
    ):
        kind = event.get("event")
        if kind == "on_chat_model_stream":
            content = event["data"]["chunk"].content
            if content:
                yield content
