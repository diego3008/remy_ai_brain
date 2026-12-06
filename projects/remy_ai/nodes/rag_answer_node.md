---
project: remy_ai
covers: [src/nodes/rag_answer_node.py]
commit: 1f5f7d8
taken: 2026-11-30
---

# rag_answer_node

The one node of the business-inquiry subgraph. It answers a customer's question using only text retrieved from the restaurant knowledge base.

## The tool

`search_restaurant_info(query: str) -> str` is a LangChain `@tool`. It only delegates to `retrieve_context(query)` (`utils/rag_utils.md`) and returns the context string. The node calls it **directly** with `search_restaurant_info.invoke({"query": ...})`. The LLM is not given the tool and never decides to call it, so there is no LLM tool-calling in remy_ai yet.

## The node

`rag_answer_node(state: BusinessInquiryState) -> dict`:

1. **Find the question:** `state["current_message"]`, unwrapped with `getattr(current, "content", current)` so it accepts a message object or a plain string. If that is blank, it falls back to `state["messages"][-1].content`.
2. **Retrieve:** invoke the tool with the question.
3. **Answer:** `PromptTemplate(BUSINESS_INQUIRY_PROMPT) | ChatOpenAI(model="gpt-6-luna")`, filled with `context` and `question`.
4. **Return a partial update:** `{"messages": [answer], "retrieved_context": context}`. It no longer writes `current_flow`, which now means the flow in progress (`graphs/main_graph.md`).

## The prompt

`BUSINESS_INQUIRY_PROMPT` tells the model to answer with ONLY the given context, to reply in the customer's language, and to say it lacks the information when the context does not contain the answer, instead of guessing. The knowledge base is in Spanish.

## Gotchas

- The answer is only as good as the knowledge base, and the knowledge base has restaurant info and FAQs but **no dish list or prices** (see `utils/rag_utils.md`). Menu and price questions will get "I don't have that information" until dishes come from somewhere, such as remy_api's menus and dishes.
- A new `ChatOpenAI` is built on every call, and the model name is hard-coded.
- `retrieved_context` is stored in state on every turn, so it also lands in the checkpointed thread.

## Tests

`tests/test_rag_feature.py` patches the names in this module: `monkeypatch.setattr(rag_node_module, "ChatOpenAI", FakeLLM)` and `monkeypatch.setattr(rag_node_module, "retrieve_context", ...)`. It covers the tool delegating to retrieval, the answer using retrieved context, the fallback to the last message, and a plain-string `current_message`.
