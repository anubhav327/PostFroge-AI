import os
from typing import TypedDict,Annotated
from langgraph.graph import StateGraph, START, END, add_messages
from langgraph.prebuilt import ToolNode
from langchain_mistralai import ChatMistralAI
from langchain_groq import ChatGroq
from langchain_tavily import TavilySearch
from dotenv import load_dotenv
load_dotenv()

#Tools

Search_Tool = TavilySearch(max_result = 3)


Tool =[Search_Tool]

#LLM


writer_llm =  ChatGroq(model="openai/gpt-oss-120b",temperature=0.7)

writer_llm_with_tool = writer_llm.bind_tools(Tool)

#Reviwer

Reviwer_llm =  ChatGroq(model="openai/gpt-oss-20b", temperature=0.2)

#state building

class State(TypedDict):
    topic : str
    messages : Annotated[list,add_messages]
    draft : str
    review_feedback : str
    is_approved : bool 
    attempt : int


#Nodes

WRITER_SYSTEM_PROMPT = (
    "You are an expert LinkedIn content writer. Your job is to write"
    "engaging professional LinkdIn posts about the given topic."
    "If the topic required up-to-date information statistics, or"
    "current trends, use the web search tool to gather fresh context"
    "before writing. If you have already received feedback on a"
    "previous draft, carefully address every point in the new dreft."
    "Rules for good LinkdIn posts: strong hook in the first line,"
    "I clear takeaway, easy to skim (short paragraphs),around "
    "150-200 words, ends with a question or call-to-action to invite"
    "engagement. Do not use hashtags  Do not use markdown formatting like ** or #"
)

def writer_node(state: State) -> dict:
    """Writes (or rewrites) the LinkedIn post. Uses Tavily first on attempt 1."""
    messages = state.get("messages", [])
    last_msg = messages[-1] if messages else None
    topic = state.get("topic")

    # 1. If returning from TavilySearch, force the writer_llm (without tools) to write the full post
    if last_msg and getattr(last_msg, "type", "") == "tool":
        final_prompt = (
            f"Using the search results above, write the complete LinkedIn post on '{topic}'. "
            "Follow all rules: 150-200 words, strong hook on line 1, short skimmable paragraphs, "
            "one clear takeaway, engaging closing question, and NO hashtags. Output ONLY the post."
        )
        response = writer_llm.invoke([("system", WRITER_SYSTEM_PROMPT)] + messages + [("human", final_prompt)])
        return {"messages": [response]}

    attempt = state.get("attempt", 0) + 1
    previous_feedback = state.get("review_feedback")

    if attempt == 1:
        user_msg = (
            f"Write a 150-200 word LinkedIn post on this topic: {topic}. "
            "Search the web first if you need current facts or statistics."
        )
        response = writer_llm_with_tool.invoke([("system", WRITER_SYSTEM_PROMPT), ("human", user_msg)])
    else:
        user_msg = (
            f"Your previous draft on '{topic}' was rejected.\n"
            f"Reviewer feedback:\n{previous_feedback}\n\n"
            "Rewrite the full 150-200 word LinkedIn post fixing every single issue above. "
            "Output ONLY the LinkedIn post—no intro or explanation."
        )
        # Use writer_llm directly on rewrites so it writes the full post immediately
        response = writer_llm.invoke([("system", WRITER_SYSTEM_PROMPT), ("human", user_msg)])

    return {
        "messages": [("human", user_msg), response],
        "attempt": attempt,
    }

tool_node = ToolNode(Tool)

def extract_draft_node(state : State) ->dict:
    """After the writer finishes tool calls, pulls the final text out as the draft."""
    messages = state.get("messages",[])
    last_messages = messages[-1] if messages else None
    if last_messages is None:
        return {"draft":" "}
    draft = last_messages.content
    print(f"\n\nGenerated Post\n{draft}\n")
    return {"draft" : draft}

REVIEWER_SYSTEM_PROMPT = (
    "You are a strict LinkdIn content You judge whether a"
    "post is publish-ready Evalute against these criteria:\n"
    "1. strong hook in the first line \n"
    "2. One clear valuable takeaway\n"
    "3. Easy to skim - uses short paragraphs\n"
    "4. Roughly 150-200 words\n"
    "5. Ends with an engaging question or CTA\n"
    "6. Professional but human tone (not corporate-robotic)\n"
    "7. No hashtags\n\n"
    """Respond in exactly this format:\n
    VERDICT:APPROVED or REJECTED\n
    FEEDBACK: <one short paragraph explaining why>\n\n
    Be strict but fair. Approve only if the post genuinely meets all
    criteria. Rejected if even one criterion is clearly missing."""
)

def reviewer_nodes(state:State)->dict:
    """Reviews the draft and decides: approve or reject with feedback. """
    draft = state.get("draft")


    prompt  =(
        f"review this LinkdIn post draft :\n"
        f"{draft}\n"
        f"give your reviews"
    )

    Response = Reviwer_llm.invoke(
        [("system",REVIEWER_SYSTEM_PROMPT),("human",prompt)]
    )
    review_text = Response.content.strip()

    is_approved = "APPROVED" in  review_text.upper().split()[0]
    
    if "FEEDBACK" in review_text:
        feedback = review_text.split("FEEDBACK:",1)[1].strip()
    else:
        feedback =review_text

    verdict = "APPROVED" if is_approved else "REJECTED"
    print(f"[Verdict:{verdict}]")
    print(f"[Feedback:{feedback}]")

    return {
        "review_feedbeck":feedback,
        "is_approved": is_approved
    }
#Rauter Function

def should_use_tool(state:State):
    last_messages = state.get("messages")[-1]


    if getattr(last_messages,"tool_calls",None):
        return "Tools"
    return "Extract_draft"

def should_stop_looping(state:State):
    if state.get("is_approved"):
        print("post has been approved\n")
        return END
    if state.get("attempt",0)>=3:
        print("reached max attempts")
        return END
    return "Writer"


# Build the graph

graph = StateGraph(State)


graph.add_node("Writer",writer_node)
graph.add_node("Tools",tool_node)
graph.add_node("Extract_draft", extract_draft_node)
graph.add_node("Reviewer",reviewer_nodes)

graph.add_edge(START,"Writer")


graph.add_conditional_edges(
    "Writer",should_use_tool
)

graph.add_edge("Tools","Reviewer")
graph.add_edge("Extract_draft","Reviewer")

graph.add_conditional_edges(
    "Reviewer",should_stop_looping
)


app = graph.compile()

