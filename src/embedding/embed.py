from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import Chroma

class Embedding:
    """A class to handle embedding creation and storage."""
    def __init__(self, model_name):
        self.model_name: str = model_name
        self.embeddings = OllamaEmbeddings(model=self.model_name)
        self.vectorstore = None

    def create_vectorstore(self, doc_chunks):
        """Creates a vector store from the given document chunks. Use smaller chunk size for stronger embedding."""
        # Optionally, chunking can be handled here for even smaller chunks
        self.vectorstore = Chroma.from_documents(doc_chunks, self.embeddings)

    def as_retriever(self, top_k=3):
        """Returns a retriever for the vector store with top_k results."""
        if self.vectorstore is None:
            raise ValueError("Vector store has not been created yet.")
        return self.vectorstore.as_retriever(search_kwargs={"k": top_k})

    def ask(self, query, top_k=3):
        """Asks a question using the retriever and LLM, returns top_k most relevant docs with scores."""
        retriever = self.as_retriever(top_k=top_k)
        # Chroma retriever does not return scores by default, so use similarity_search_with_score
        results = self.vectorstore.similarity_search_with_score(query, k=top_k)
        context = "\n".join([
            f"[Relevance: {score:.2f}] {doc.page_content}" for doc, score in results
        ])

        prompt = f"""
        Answer the question based on the context below. Each context chunk is labeled with a relevance score (lower is more relevant).

        Context:
        {context}

        Question:
        {query}
        """

        return prompt