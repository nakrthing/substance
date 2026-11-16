"""
graph.py - build an evidence-grounded retrieval agent.

Build a LangGraph that:
  - exposes two tools over the same case file: `retrieve` (dense/semantic
    search) and `search` (exact keyword search)
  - lets the agent ROUTE between them: retrieve for narrative/evidentiary
    questions (what happened, what someone said or saw); search for exact
    identifiers (case numbers, card numbers, exhibit labels) that dense
    vector search often ranks poorly, since they're rare, meaning-free
    tokens rather than semantic content. Fall back to the other tool if the
    first one returns nothing relevant.
  - keeps a hard iteration cap

Expose `build_graph()` and `run(question) -> (answer, trace)`.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

from langgraph.graph import StateGraph, END
from typing import TypedDict, Annotated, Optional
import operator

from llm import complete
# from retriever import retrieve

MAX_STEPS = 8
CORPUS = Path(__file__).parent / "data" / "corpus"


def search(query: str) -> str:
    """Search the raw case files for exact tokens or identifiers.

    Use this for rare identifiers such as case numbers, card numbers, and
    exhibit labels. It complements semantic retrieval because an identifier
    can be important even when its characters carry little semantic meaning.
    """
    # tokenize the query and each corpus file case-insensitively; strip
    # punctuation from token edges while preserving internal hyphens; require
    # every meaningful query token to occur in a matching line or document;
    # return the matching source filename and enough surrounding text to serve
    # as evidence. Return a clear not-found result when there are no matches.
    # For example, normalize "#MT-55120" and "MT-55120" to the same token.

    corpus_files = [f for f in CORPUS.iterdir()]
    corpus_texts = [f.read_text().lower() for f in corpus_files]

    idx = -1
    correct_text = ""
    for corpus_text in corpus_texts:
        idx = corpus_text.find(query.lower().strip())
        if idx == -1:
            continue
        correct_text = corpus_text
        break


    start = max(0, idx - (5 * 15))
    end = idx + (5 * 15)
    snippet = correct_text[start:end]

    if idx == -1:
        return None

    return snippet

TOOLS = {
    "search": search,
    # "retrieve": retrieve,
}


class AgentState(TypedDict):
    question: str
    messages: Annotated[list, operator.add]
    scratchpad: Annotated[list, operator.add]
    steps: int
    answer: Optional[str]

def agent_node(state : AgentState):
    # from HW1:
    """
    Call the model with the question + scratchpad + tool schemas.
    Decide: request a tool call, or produce a final answer.

    Steps:
    1. Build a prompt from state['question'] and state['observations']
    2. Include tool schemas (TOOL_SCHEMAS) so the model knows what tools exist
    3. Call complete() with the prompt and tool schemas
    4. If the response includes a tool call:
       - Extract the tool name and arguments
       - Append a message to state['messages'] with the tool request
       - Return {'messages': [...]}
    5. If the response is a final answer:
       - Store it in state['answer']
       - Return {'answer': '...', 'messages': [...]}

    The conditional edge will check state['answer'] to decide next action.
    """


    question = state['question']
    scratchpad = state['scratchpad']
    # schemas = json.dumps(TOOL_SCHEMAS, indent=2)

    prompt = f"Question: {question}"
    if scratchpad:
        prompt += "\n\nCollected evidence: " + "\n".join(scratchpad)

    if state.get("steps", 0) >= MAX_STEPS:
        prompt += (
            "You have reached the maximum number of tool steps. "
            "Do NOT output JSON. Provide your final answer now in plain text based ONLY on the Collected Evidence above.\n"
            "Quote the source evidence directly, and explicitly state if any part of the question is unsupported or cannot be proven from the documents."
        )

    system_instructions = (
        "You are an evidence-grounded retrieval agent.\n"
        "You can request one of two actions before answering:\n"
        "1. search: exact keyword/identifier search (use for case numbers, card numbers, exhibit labels).\n"
        "2. retrieve: semantic vector search (use for narrative/evidentiary questions about what happened or what someone saw/said).\n\n"
        "To call a tool, respond ONLY with a single-line JSON object having keys \"tool_name\" and \"query\".\n"
        "Example: {\"tool_name\": \"retrieve\", \"query\": \"Hopscotch Bakery rear windowsill pies June 14\"}\n\n"
        "Once the Tool observations contain enough evidence to answer the question, write a complete final answer in plain text. "
        "Quote the source evidence directly, and explicitly state if any part of the question is unsupported or cannot be proven from the documents."
    )


    response = complete(prompt, system=system_instructions)

    tool, query = None, None


    try:
        json_response = json.loads(response)
        if isinstance(json_response, dict):
            tool = json_response.get("tool_name")
            query = json_response.get("query")
        else:
            pass
    except json.JSONDecodeError:
        # NO TOOL CALL?? final answer
        pass

    if tool and query:
        return {"messages": [f"{tool}({ {'query': query} })"]}
    else:
        #must be a final answer
        return {
            "answer": response,
            "messages": ["Agent provided a final answer."]
        }


def tools_node(state: AgentState) -> dict:
    """
    Execute the tool the agent asked for; append its result to scratchpad.

    Steps:
    1. Parse the last message from state['messages'] to extract:
       - tool name (e.g., 'lookup_financial_data')
       - tool arguments (e.g., {'company': 'Northstar', 'quarter': 'Q3'})
    2. Look up the tool in TOOLS dict and call it with the arguments
    3. Capture the result (or error message if tool fails)
    4. Append the observation to state['observations']
    5. Increment state['steps']
    6. Return {'observations': [...], 'steps': new_step_count}

    This observation will be fed back to agent_node in the next iteration.
    """

    last_message = state['messages'][-1]

    try:
        tool_name, args_str = last_message.split("(", 1)
        args_str = args_str.rstrip(")")

        args = ast.literal_eval(args_str) if args_str else {}

        tool_func = TOOLS.get(tool_name)
        if tool_func:
            result = tool_func(**args)
        else:
            result = f"Error: Tool '{tool_name}' not found."

    except Exception as e:
        result = f"Error executing tool '{last_message}': {str(e)}"

    if not result and "query" in args:
        fallback_tool = "retrieve" if tool_name == "search" else "search"
        fallback_res = TOOLS[fallback_tool](**args)
        observation = (
            f"Tool '{tool_name}' with query {args['query']!r} returned no results. "
            f"Fallback to '{fallback_tool}' returned: {fallback_res}"
        )
    else:
        observation = f"Result of {last_message}: {result}"

    return {
        "scratchpad": [observation],
        "steps": state.get('steps', 0) + 1
    }



def should_continue(state: AgentState) -> str:
    """
    Conditional edge: decide whether to loop or stop.

    Return 'tools' to call the tools node next.
    Return 'end' to stop the loop and return the final answer.

    Stop if:
    - state['answer'] is not empty (agent gave a final answer), OR
    - state['steps'] >= MAX_STEPS (force-stop to avoid infinite loops)

    Otherwise, keep looping.
    """

    if state.get("answer") or state.get('steps', 0) >= MAX_STEPS:
        return "end"
    return "tools"

def build_graph():
    g = StateGraph(AgentState)
    g.add_node("agent", agent_node)
    g.add_node("tools", tools_node)
    g.set_entry_point("agent")
    g.add_conditional_edges("agent", should_continue, {"tools": "tools", "end": END})
    g.add_edge("tools", "agent")
    return g.compile()

# implement agent_node, tools_node, should_continue, build_graph(), and
# run(). The agent node should ask the model to choose search for identifiers
# and retrieve for narrative questions. The tools node should execute the
# requested tool, record its name/query/result in scratchpad, and try the other
# tool when the first result is empty or clearly unhelpful. Carry all state
# fields through each step, stop at MAX_STEPS, and return (answer, trace),
# where trace contains the ordered retrieval calls and returned evidence.
def run(question: str):
    app = build_graph()

    initial_state = {
        "question": question,
        "messages": [],
        "scratchpad": [],
        "steps": 0,
        "answer": ""
    }

    final_state = app.invoke(initial_state)

    trace = []
    for i in range(max(len(final_state.get("messages", [])), len(final_state.get("scratchpad", [])))):
        if i < len(final_state["messages"]):
            trace.append(f"Agent: {final_state['messages'][i]}")
        if i < len(final_state["scratchpad"]):
            trace.append(f"System: {final_state['scratchpad'][i]}")

    return final_state.get("answer", "No answer generated."), trace
