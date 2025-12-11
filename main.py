import os
import absl.logging

os.environ["GRPC_VERBOSITY"] = "ERROR"
os.environ["GRPC_TRACE"] = ""
absl.logging.set_verbosity(absl.logging.FATAL)

from dotenv import load_dotenv
from typing import Annotated
from typing_extensions import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import InMemorySaver

from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage

#tools
from tools import multiply, list_files, read_file

load_dotenv()
memory = InMemorySaver()

# --- 1. Define Tools ---
# We bring in the tools we defined in tools.py
tools = [multiply, list_files, read_file]

# --- 2. Initialize Model ---
llm = init_chat_model("google_genai:gemini-2.5-flash")
llm_with_tools = llm.bind_tools(tools)

# --- 3. Define State ---
class State(TypedDict):
    # 'add_messages' ensures that new messages are appended to the history
    messages: Annotated[list, add_messages]

# --- 4. Define Nodes ---
def chatbot(state: State):
    # We prepend a SystemMessage to guide the agent's behavior
    system_prompt = SystemMessage(content=(
        "You are a helpful Developer Assistant. "
        "You have access to tools to list and read files in the current directory. "
        "Use them to help the user understand the project structure or answer questions about code."
    ))
    
    # We combine the system prompt + conversation history
    messages = [system_prompt] + state["messages"]
    
    return {
        "messages": [llm_with_tools.invoke(messages)]
    }

# --- 5. Build Graph ---
graph_builder = StateGraph(State)

graph_builder.add_node("chatbot", chatbot)
graph_builder.add_node("tools", ToolNode(tools))

graph_builder.add_edge(START, "chatbot")
graph_builder.add_conditional_edges("chatbot", tools_condition)
graph_builder.add_edge("tools", "chatbot")

graph = graph_builder.compile(checkpointer=memory)

print("--- Developer Assistant Ready ---")
print("Try asking: 'What files are in this directory?' or 'Read the requirements.txt file'.")

while True:
    try:
        user_input = input("User: ")
        if user_input.lower() in ["exit", "quit", "q"]:
            print("Goodbye!")
            break
        
        # Stream the output so we can see what's happening
        events = graph.stream(
            {"messages": [{"role": "user", "content": user_input}]},
            config={"configurable": {"thread_id": "1"}},
            stream_mode="values"
        )
        
        for event in events:
            if "messages" in event:
                last_msg = event["messages"][-1]
                # If it's a Tool Message, print it to show the "Thought Process"
                if last_msg.type == "tool":
                    print(f"   [Tool Output]: {last_msg.content[:100]}...") # Truncate long outputs
                
        # Print the final AI response
        snapshot = graph.get_state({"configurable": {"thread_id": "1"}})
        if snapshot.values and snapshot.values["messages"]:
            print(f"Assistant: {snapshot.values['messages'][-1].content}")
            
    except KeyboardInterrupt:
        break
    except Exception as e:
        print(f"An error occurred: {e}")