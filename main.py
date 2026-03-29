from src.document.doc import Document
from src.document.simple_doc import SimpleDoc
from src.embedding.embed import Embedding
from src.llmclient.ai_client import AIClient

def process_application(payload):
    job_title = payload["source"].get("title", "")
    job_description = payload["source"].get("description", "")
    job_other = payload["source"].get("other", "")
    cover_letter_content = payload.get("cover_letter", "")
    cv_content = payload.get("cv", "")

    # Use uploaded cover letter if present, else use job description as document
    if cover_letter_content:
        doc_source = cover_letter_content
    else:
        doc_source = job_description

    # Create Document instance from text (simulate file upload)
    document = Document()
    document.documents = [SimpleDoc(doc_source)]
    split_docs = document.chunks()

    embedding = Embedding(model_name="nomic-embed-text")
    embedding.create_vectorstore(split_docs)
    retriever = embedding.as_retriever()

    # Compose a query based on job info and user input
    query = f"Given the following job application information: Title: {job_title}, Description: {job_description}, Other: {job_other}. Analyze the cover letter/CV provided and give explicit feedback on how well the cover letter/CV matches the job description and any suggestions for improvement. Also give it a rating from 1-10 based on relevance and quality."

    system_prompt = f"You are a recruiter for {job_title} that provides detailed feedback on job applications based on the provided job description and cover letter/CV. Focus on relevance, quality, and specific suggestions for improvement. This is specifically for the Danish job market -- in Copenhagen. Keep that in mind with regards to lessened emphasis on formality and more emphasis on warmth and approachability in the cover letter."

    prompt = embedding.ask(query)

    ai_client = AIClient(model_name="llama3.2", system_prompt=system_prompt)
    response = ai_client.ask(prompt)

    # Also ask the LLM to produce a revised/suggested cover letter based on the
    # original cover letter (or job description if no cover letter was provided).
    try:
        rewrite_prompt = (
            f"Rewrite the following cover letter to be concise yet human, highly relevant to the job '{job_title}',"
            " and persuasive. Allow for it to be professional, while also coming across as warm and approachable."
            " Return only the rewritten cover letter text without commentary.\n\n"
            f"Original cover letter:\n{cover_letter_content}\n\nJob description:\n{job_description}"
        )
        suggested = ai_client.ask(rewrite_prompt)
    except Exception:
        suggested = ""

    return {"feedback": response, "suggested": suggested}

if __name__ == "__main__":
    # Example usage for CLI/testing
    payload = {
        "source": {
            "title": "Sample Job Title",
            "description": "Sample job description.",
            "other": "Other info."
        },
        "cover_letter": "Sample cover letter text.",
        "cv": "Sample CV text."
    }
    print(process_application(payload))


# if __name__ == "__main__":
#     #Load document
#     document = Document(
#         content_source="./data/data1.docx"
#         )
#     document.content()
#     #Load content into chunks
#     split_docs = document.chunks()

#     #Create embeddings and vectorstore
#     embedding = Embedding(model_name="nomic-embed-text")
#     embedding.create_vectorstore(split_docs)

#     #Create retriever
#     retriever = embedding.as_retriever()

#     #Get prompt for a query
#     query = "What is this document about?"
#     prompt = embedding.ask(query)

#     #Get response from LLM
#     ai_client = AIClient(model_name="llama3.2")
#     response = ai_client.ask(prompt)

#     #Response printed
#     print(response)