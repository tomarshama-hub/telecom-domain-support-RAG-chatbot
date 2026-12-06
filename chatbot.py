"""
Telecom RAG Assistant - conversational chatbot

Run after ingest.py has created the vectorstore:
    python chatbot.py

Set OPENAI_API_KEY as an environment variable before running.
"""

import os

from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.vectorstores import FAISS
from langchain_core.prompts import ChatPromptTemplate


REFUSAL = "I don't have enough information in the provided documents."
RELEVANCE_THRESHOLD = 0.25

if not os.getenv("OPENAI_API_KEY"):
    raise EnvironmentError(
        "OPENAI_API_KEY is missing. Set it as an environment variable before running."
    )

# Load the same embedding model used to build the FAISS index.
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

if not os.path.isdir("vectorstore"):
    raise FileNotFoundError(
        "The vectorstore/ folder was not found. Run python ingest.py first."
    )

# Only load a FAISS index that you created and trust yourself.
vectorstore = FAISS.load_local(
    "vectorstore",
    embeddings,
    allow_dangerous_deserialization=True
)

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
chat_history = []


def telecom_chat(user_question):
    global chat_history

    # Step 1: Understand follow-up questions.
    if chat_history:
        history_text = "\n".join(
            f"{msg['role']}: {msg['content']}"
            for msg in chat_history[-6:]
        )

        rewrite_prompt = f"""
Convert the user's question into a standalone search query.
Use conversation history to understand follow-up questions.
Do not answer the question.

Conversation history:
{history_text}

User question:
{user_question}

Standalone search query:
"""
        search_query = llm.invoke(rewrite_prompt).content
    else:
        search_query = user_question

    # Step 2: Retrieve relevant documents.
    results = vectorstore.similarity_search_with_relevance_scores(
        search_query,
        k=4
    )

    # Step 3: Keep results above the configured relevance threshold.
    relevant_docs = [
        doc for doc, score in results
        if score >= RELEVANCE_THRESHOLD
    ]

    if not relevant_docs:
        answer = REFUSAL
    else:
        # Step 4: Prepare retrieved context.
        context = "\n\n".join(
            f"Source: {doc.metadata.get('source', 'Unknown')}\n"
            f"Page: {doc.metadata.get('page', 'Unknown')}\n"
            f"Content: {doc.page_content}"
            for doc in relevant_docs
        )

        # Step 5: Generate an answer grounded in retrieved context.
        prompt = ChatPromptTemplate.from_messages([
            ("system", """
You are a Telecom Domain Support Assistant.
Answer strictly using the provided document context.

Rules:
1. Do not use outside knowledge.
2. Do not invent technical information.
3. If the answer is not supported by the context, respond exactly:
   I don't have enough information in the provided documents.
4. Use conversation history only to understand the user's follow-up question.
5. Provide concise and accurate answers.
6. Mention the source document when possible.

Retrieved document context:
{context}
"""),
            ("human", """
Previous conversation:
{history}

Current question:
{question}
""")
        ])

        history_text = "\n".join(
            f"{msg['role']}: {msg['content']}"
            for msg in chat_history[-6:]
        )

        response = llm.invoke(
            prompt.format_messages(
                context=context,
                history=history_text,
                question=user_question
            )
        )
        answer = response.content

    # Step 6: Maintain conversation history.
    chat_history.append({"role": "user", "content": user_question})
    chat_history.append({"role": "assistant", "content": answer})

    return answer


def main():
    print("Telecom Domain Support Assistant")
    print("Type 'exit', 'quit', or 'stop' to end the conversation.")

    while True:
        question = input("\nYou: ").strip()

        if question.lower() in ["exit", "quit", "stop"]:
            print("Chatbot: Goodbye!")
            break

        if not question:
            continue

        answer = telecom_chat(question)
        print("\nTelecom Assistant:", answer)


if __name__ == "__main__":
    main()
