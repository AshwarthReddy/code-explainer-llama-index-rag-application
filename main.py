# Code Documentation: Assistant -Understand any codebase

"""
1. This system is specifically designed to assist users in understanding any codebase. It provides explanations, insights, and clarifications about the code, making it easier for developers to comprehend complex code structures and functionalities. Whether you're a beginner trying to learn programming or an experienced developer looking to understand a new codebase, this assistant is here to help you navigate through the code with ease.
2. Extracts medatadata (file paths, functions, classes, etc.) from the codebase and uses it to provide context-aware explanations and insights about the code. This allows users to quickly grasp the structure and functionality of the codebase, making it easier to understand and work with.
3. Answers quetions about the codebase, providing detailed explanations and insights based on the extracted metadata. Users can ask specific questions about the code, and the assistant will provide relevant information to help them understand the code better.
"""


from llama_index.core import(
VectorStoreIndex,
SimpleDirectoryReader,
Settings,
ServiceContext
)

from llama_index.llms.ollama import Ollama
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.core.node_parser import CodeSplitter, SimpleNodeParser
from llama_index.core.extractors import SummaryExtractor
from pathlib import Path


Settings.llm = Ollama(
    model='qwen2.5:32b',
    request_timeout=120,
    temperature=0.1
)

Settings.embed_model = HuggingFaceEmbedding(model_name="BAAI/bge-small-en-v1.5")


def index_code_base(codebase_path: str):
    """
    Index a code repossitry with smart code-aware chunking
    
    key diffarence from docment indexing
    1. uses codeSPlitter (understads syntax, dosesn't break functions in the middle
    2. Respects the code structure (files, classes, functions) and extracts metadata to provide better context for the codebase
    3. smaller chunkc (code is dense).
    """

    documents  = SimpleDirectoryReader(
        codebase_path,
        recursive=True,
        required_exts=['.py', '.js', '.java', '.cpp', '.c', '.cs', '.go', '.rb', '.php'],
        exclude=[
            'node_modules', 'venv', '__pycache__', 'dist', 'build', '.git', '.github'
        ]
    ).load_data()

    print(f"Loaded {len(documents)} documents from the codebase.")


    #=========================================
    # Step 2: Create a code-aware node parser
    #========================================= 
    """
    Why codesplitter vs regular text splitter?
    1. CodeSplitter understands the syntax and structure of code, allowing it to split code into meaningful chunks without breaking functions, classes, or logical blocks in the middle. This ensures that the context of the code is preserved, making it easier for users to understand the functionality of each chunk.
    2. Regular text splitters may break code at arbitrary points, which can lead to loss of context and make it difficult for users to understand the code. For example, if a function is split in the middle
    """

    # Use SimpleNodeParser which doesn't have the tree-sitter compatibility issue
    splitter = SimpleNodeParser.from_defaults(
        chunk_size=1500,
        chunk_overlap=250
    )

    # split documents into chunks (called nodes in llama-index)
    nodes = splitter.get_nodes_from_documents(documents)
    print(f"Split documents into {len(nodes)} code-aware nodes.")
    # each node contains:
    # --text: the code chunk
    # --metadata: file path, line numbers, function/class name (if applicable)

    #=========================================
    # Step 3: Build index from code chunks
    #=========================================
    index = VectorStoreIndex(nodes, show_progress=True)
    print("Built vector store index from code chunks.")
    return index


def create_query_engine(index):
    """
    Create specialized query engine for codebase understanding
    """

    return index.as_query_engine(
        similarity_top_k=5,
        response_mode="tree_summarize",
        verbose=True
    )

    # use summary extractor to get a high-level overview of the codebase
    summary_extractor = SummaryExtractor()
    index.set_summary_extractor(summary_extractor)

    # create a retriever that uses the vector store index to retrieve relevant code chunks based on user queries
    retriever = index.as_retriever()

    # create a query engine that uses the retriever to answer questions about the codebase
    query_engine = retriever.as_query_engine()
    return query_engine



def main():
    print("Hello from code-explainer-llama-index-rag-application!")
    """
    MAIN WORKFLOW:
    1. Index your codebase
    2. Ask questions about code structure/implementation
    3. Get answers with relavant code snippets and explanations
    """

    #==========================================
    # STEP 4: Index your codebase
    #==========================================
    codebase_path = "/Users/ashwarthbhupathi/Desktop/anr-code/spring-boot-microservices-book-store"
    index = index_code_base(codebase_path)

    # create a query engine to ask questions about the codebase
    query_engine = create_query_engine(index)


    #==========================================
    # STEP 5: Ask questions about the codebase
    #==========================================
    queries = [
        "How does the authentication system works'?"
        "can you please list down all API endpoints in the codebase and their functionality?",
    ]

    for query in queries:
        print(f"\nQuery: {query}")
        response = query_engine.query(query)
        print(f"Response: {response}")
        print("Relavent file refarenced in the response:")
        for node in response.source_nodes:
            file_path = node.metadata.get('file_path', 'N/A')
            line_start = node.metadata.get('line_start', 'N/A')
            line_end = node.metadata.get('line_end', 'N/A')
            print(f"- {file_path} (lines {line_start}-{line_end})")  



if __name__ == "__main__":
    main()
