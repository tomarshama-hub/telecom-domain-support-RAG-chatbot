"""
Telecom RAG Assistant - document ingestion

Place your PDF files inside the documents/ folder, then run:
    python ingest.py

The script creates the FAISS index inside vectorstore/.
Set OPENAI_API_KEY as an environment variable before running.
"""

import os
import glob

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS


def main():
    if not os.getenv("OPENAI_API_KEY"):
        raise EnvironmentError(
            "OPENAI_API_KEY is missing. Set it as an environment variable before running."
        )

    os.makedirs("documents", exist_ok=True)

    pdf_files = glob.glob(os.path.join("documents", "*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(
            "No PDF files found. Add your PDFs to the documents/ folder."
        )

    documents = []
    for pdf_file in pdf_files:
        print(f"Loading: {pdf_file}")
        loader = PyPDFLoader(pdf_file)
        documents.extend(loader.load())

    print("Total pages loaded:", len(documents))

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )
    chunks = text_splitter.split_documents(documents)
    print("Total document chunks:", len(chunks))

    if not chunks:
        raise ValueError("No text chunks were created. Check whether the PDFs contain extractable text.")

    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

    vectorstore = FAISS.from_documents(
        documents=chunks,
        embedding=embeddings
    )

    os.makedirs("vectorstore", exist_ok=True)
    vectorstore.save_local("vectorstore")
    print("FAISS vector database created successfully in ./vectorstore/")


if __name__ == "__main__":
    main()
