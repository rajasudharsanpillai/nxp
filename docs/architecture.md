# Data-to-LLM Architecture and RAG Design

## Objective

This document describes a high-level architecture that connects the Electricity Maps ETL pipeline (Bronze → Silver → Gold) to an LLM-powered conversational interface. The solution is intended for internal users who need factual, grounded answers about electricity production, cross-border flows, imports/exports, and trends.

## Scope

Included:
- application layer design
- infrastructure layer design
- component interactions
- how structured ETL outputs and unstructured documentation combine via RAG

Excluded:
- model training or fine-tuning
- production-grade frontend implementation
- a complete chatbot product

## Application view

### Goals

- Provide internal users with fast, grounded answers.
- Answer questions using Gold-layer data as the factual source.
- Enrich responses with domain documentation and FAQs.
- Keep the LLM query path separate from the ETL ingestion path.

### Core application components

- **ETL pipeline**: produces Bronze, Silver, and Gold artifacts from Electricity Maps API data.
- **Data storage**: holds raw JSON, normalized datasets, and business-ready outputs.
- **RAG ingestion service**: indexes Gold outputs and domain documents for retrieval.
- **Retrieval service**: finds relevant evidence for each user query.
- **Prompt orchestration**: constructs grounded prompts for the LLM.
- **Chat interface**: internal UI or API used by analysts, managers, and engineers.

### Application architecture diagram

> Note: this section uses Mermaid syntax. If your editor does not render Mermaid diagrams, open the file in Markdown preview or use a Mermaid preview extension.

```mermaid
flowchart LR
  User[Internal users: analysts / managers / engineers]
  Chat[Chat UI / Query API]
  Prompt[Prompt orchestration]
  Retrieve[Retrieval service]
  Index[RAG index: Gold + docs]
  ETL[ETL pipeline]
  Storage[Data storage: Bronze / Silver / Gold]
  Docs[Domain docs / FAQs]

  User --> Chat
  Chat --> Prompt
  Prompt --> Retrieve
  Retrieve --> Index
  Index --> Storage
  Index --> Docs
  Storage --> ETL
  ETL --> Storage
  Docs --> Index
  Retrieve --> Prompt
  Prompt --> Chat
```

Application flow:
- Internal users query the Chat UI.
- The Chat UI sends the question to prompt orchestration.
- Prompt orchestration calls the retrieval service.
- Retrieval searches the RAG index over Gold data and documentation.
- The RAG index is built from stored structured data and docs.
- Retrieved evidence is returned to prompt orchestration.
- Prompt orchestration sends the assembled prompt back to the Chat UI.

### User-facing capabilities

- Natural language questions about electricity mix, flows, and trade.
- Grounded answers backed by Gold-layer data.
- Explanatory context from documentation and domain knowledge.
- Traceability to source artifacts when needed.

### Application responsibilities

- **ETL pipeline**: ingest raw API data, normalize to Silver, and aggregate to Gold.
- **Data storage**: store raw Bronze JSON for audit, Silver tables for normalized analysis, and Gold outputs for decision support.
- **RAG ingestion**: convert Gold tables and docs into searchable vectors.
- **Retrieval service**: answer user queries by returning the most relevant pieces of evidence.
- **Prompt orchestration**: merge retrieved evidence into a safe, factual prompt.
- **Chat interface**: present the answer and optionally show source references.

## Infrastructure view

### Infrastructure objectives

- support reliable ETL execution
- provide durable storage for structured and unstructured assets
- deliver fast semantic retrieval for RAG queries
- isolate the LLM layer from the ingestion pipeline

### Infrastructure components

- **Orchestration**: scheduler or workflow engine for ETL and RAG ingestion.
- **Compute**: batch workers for Python ETL and indexing.
- **Storage**:
  - object store / filesystem for Bronze raw JSON
  - Delta/Parquet storage for Silver and Gold datasets
  - document repository for FAQs and architecture notes
- **Vector database**: stores embeddings for documents and Gold data.
- **LLM endpoint**: managed or self-hosted model service.
- **Monitoring and security**: logs, alerts, access controls.

### Infrastructure architecture diagram

> Note: this section uses Mermaid syntax. If your editor does not render Mermaid diagrams, open the file in Markdown preview or use a Mermaid preview extension.

```mermaid
flowchart TB
  subgraph ETL
    Scheduler[Scheduler / Orchestrator]
    ETLWorker[Python ETL worker]
    Bronze[Bronze JSON storage]
    Silver[Silver Delta / Parquet]
    Gold[Gold Delta / Parquet]
  end

  subgraph RAG
    DocLoader[Document ingestion]
    Indexer[Embedding service]
    VectorDB[Vector database]
    Retrieval[Retrieval API]
  end

  subgraph LLM
    PromptService[Prompt orchestration]
    Model[LLM service]
  end

  subgraph Users
    ChatUI[Chat UI / API]
  end

  Users --> ChatUI --> PromptService --> Model
  PromptService --> Retrieval --> VectorDB
  VectorDB --> Indexer --> DocLoader
  DocLoader --> VectorDB
  ETLWorker --> Bronze
  ETLWorker --> Silver
  ETLWorker --> Gold
  Gold --> DocLoader
  Scheduler --> ETLWorker
  Scheduler --> Indexer
```

Infrastructure flow:
- A scheduler triggers the ETL worker and the indexing process.
- The ETL worker writes Bronze, Silver, and Gold data to storage.
- Gold output is consumed by document ingestion for RAG indexing.
- The indexing service builds embeddings and stores them in the vector database.
- Users submit queries through the Chat UI.
- The Chat UI sends queries to prompt orchestration and the retrieval API.
- Retrieval uses the vector database to find relevant Gold records and documentation.
- Prompt orchestration sends the assembled prompt to the LLM service.

### Infrastructure deployment notes

- **Compute** can be deployed on on-premises servers, cloud VMs, or containers.
- **Storage** should support Delta Lake/Parquet for Silver and Gold and durable object storage for Bronze.
- **Vector DB** should allow fast semantic search and be separate from the primary ETL store.
- **LLM service** should be treated as an external API, with the prompt service handling payload construction.
- **Security** should control access to internal users, data artifacts, and the LLM endpoint.

## Component interactions

1. The scheduler triggers the ETL pipeline on a cadence or on demand.
2. The ETL worker loads Electricity Maps API responses and writes Bronze JSON.
3. Silver transformation normalizes raw data into typed flow and mix tables.
4. Gold aggregation creates daily electricity mix percentages and net import/export summaries.
5. The RAG ingestion process reads Gold outputs and domain documentation.
6. Embeddings are generated and stored in the vector database.
7. A user submits a natural language query through the chat interface.
8. The retrieval service queries the vector DB and returns relevant Gold and document evidence.
9. The prompt service composes a grounded prompt using the retrieved evidence.
10. The LLM service generates a factual response that is returned to the user.

## RAG integration

### What is indexed

- **Structured Gold data**: daily mix, imports, exports, and trend summaries.
- **Unstructured documentation**: README, architecture notes, FAQs, business rules.

### Why this matters

- Gold data provides the factual basis for numeric answers.
- Documentation provides context, definitions, and domain explanations.
- RAG allows the model to answer questions with both hard facts and narrative context.

### Example query flow

- Query: “What was France’s net import/export on 2026-04-25?”
- Retrieval returns the Gold net imports/export record for France and relevant docs explaining zone naming.
- Prompt service builds a context-rich prompt that includes the numeric record and documentation.
- The model answers with a grounded response and cites source evidence.

## Design decisions

- **Separated ETL layers** ensure raw auditability, clean ingest, and business-ready analytics.
- **Delta/Parquet storage** ensures schema enforcement and easy querying.
- **RAG** is the bridge between structured data and unstructured knowledge.
- **Decoupled LLM** means the model service can be swapped without changing the ETL or retrieval pipeline.
- **Internal user focus** emphasizes analysis, trend discovery, and data grounding.

## Notes

This is a design-level architecture for a data-to-LLM solution. It defines the target application and infrastructure views, component interactions, and RAG-enabled query flow, without building a full chatbot implementation.
