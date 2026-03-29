"""
Defines the Document class, which represents a piece of text and its associated metadata."""
from dataclasses import dataclass, field
from langchain_community.document_loaders import Docx2txtLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

@dataclass
class Document:
    """A class representing a document with its content and metadata."""
    content_source: str=""
    documents: list = field(default_factory=list)

    def content(self):
        """Loads the document content from the specified source."""
        if self.content_source.endswith(".docx"):
            loader = Docx2txtLoader(self.content_source)
        elif self.content_source.endswith(".txt"):
            loader = TextLoader(self.content_source)
        elif type(self.content_source) == bytes:
            # Handle byte content (e.g., from an uploaded file)
            loader = TextLoader(self.content_source)
        else:
            raise ValueError("Unsupported file format. Please provide a .docx or .txt file.")
        self.documents = loader.load()
    
    def chunks(self, chunk_size=500, chunk_overlap=50):
        """Splits the document into chunks."""
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
        return text_splitter.split_documents(self.documents)