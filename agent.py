# pip install "langchain>=1.0.0" langgraph langchain-mcp-adapters "langchain[openai]" mcp

import asyncio
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_google_vertexai import VertexAI
from langchain_mcp_adapters.client import MultiServerMCPClient

# 按你的环境改这三项
JAVA = "/Applications/Burp Suite Community Edition.app/Contents/Resources/jre.bundle/Contents/Home/bin/java"            # 用 Burp 自带 JRE 最省心
MCP_PROXY_JAR = "/Users/jli17/Projects/VulnSage/mcp-proxy.jar"   # Burp MCP 扩展自带的 stdio 代理 jar
BURP_SSE_URL = "http://127.0.0.1:9876"         # 在扩展设置里看到的 SSE URL/端口

SYSTEM_PROMPT = """You are an information security expert.
- Only use read-only Burp tools (HTTP history / sitemap / passive issues).
- Do NOT actively attack or send new requests.
- Deduplicate, cluster by severity, and propose remediations.
"""

async def main():
    # 1) 建一个多服务器 MCP 客户端；这里只连一个“burp”（走 stdio 代理）
    mcp_clients = MultiServerMCPClient({
        "burp": {
            "transport": "stdio",
            "command": JAVA,
            "args": ["-jar", MCP_PROXY_JAR, "--sse-url", BURP_SSE_URL],
        }
    })

    # llm = VertexAI(
    #     model_name="gemini-2.5-pro",
    #     temperature=0.2,
    #     max_output_tokens=20480,
    #     streaming=True
    # )

    # 2) 从 burp MCP server 拉取工具并交给 Agent
    mcp_tools = await mcp_clients.get_tools()
    for tool in mcp_tools:
      print(f"{tool.name}: {tool.description}")

    agent_with_mcp = create_agent(
        model="openai:gpt-5",           # 字符串形式可直接推断为 openai:gpt-5
        tools=mcp_tools,
        system_prompt=SYSTEM_PROMPT,
    )

    # 3) 流式调用（你也可以换成 stream_mode="messages" 做 token 级流式）
    user_msg = {
        "role": "user",
        "content": "读取 Burp 的被动扫描结果，按严重性分组列出问题并给出修复建议。"
    }
    async for chunk in agent_with_mcp.astream(
        {"messages": [user_msg]},
        stream_mode="updates",              # 也可用 "messages" 或 "values"
    ):
        # 这里的 chunk 是分步事件（model/tools 节点的更新）
        # 你可以按需把它转发到前端
        print(chunk)

if __name__ == "__main__":
    print("Loading environment variables and starting the agent...")
    load_dotenv()
    asyncio.run(main())

