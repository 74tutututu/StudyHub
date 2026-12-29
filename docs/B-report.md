# StudyHub · Learning Service

English report material for Assignment B, sections 2–6. [Reproduction guide](B-manual-acceptance.md) · [Evidence matrix](evidence/B09-results.md) · [Timed presentation](B-defence.md) · [AI4SE record](ai4se/11-B09.md)

## 2. What students can do

Alice creates a course and shares its invitation code with Bob. Bob uploads a note. Alice can download the original bytes immediately after commit. Once indexing succeeds, both students can find supporting passages in the course. A third student cannot read the course without joining. If Alice removes Bob, his existing token still identifies him, but subsequent course checks reject him.

## 3. Deployment and demonstration

The [Compose configuration](../docker-compose.yml) maps the Learning container's port 8081 to 127.0.0.1:18081. The isolated demonstration starts only Learning and its PostgreSQL container. Check GET /actuator/health for UP. In Swagger UI, sign in, authorize, create or join a course, and upload a TXT file through the file field. Record the returned note ID. When the list shows READY, search for a distinctive word and match the source's note field to that ID. Crop credentials and invitation codes out of any screenshots.

Offline mode uses PDFBox or local text extraction and keyword matching. The integration suite also exercises the live HTTP protocol against a local stub. Real WeKnora retrieval with an external PDF and a deployed release remain unverified in this handoff.

## 4. Architecture and storage

### Figure 1 · Service boundaries

```mermaid
flowchart TB
  UI["Vue in the browser"] --> Web["Nginx"]
  Web -->|/api/| API
  Web -->|/review/| Review["Review Service"]
  Review -->|"Bearer token · access or sources"| API
  Review --> RDB[("Review PostgreSQL")]
  subgraph Learning["Learning Service · Spring Boot"]
    API["Spring Security and controllers"] -->|"member check"| SQL["JDBC"]
    API --> Upload["UploadQueue"]
    Upload --> TX["Atomikos · JTA"]
    TX -->|"XA send"| MQ["Embedded ActiveMQ"]
    MQ -->|"note ID"| Worker["Worker"]
    Worker --> Index["WeKnoraClient"]
    API -->|"search or delete"| Index
    Index --> Local["Offline extraction and search"]
  end
  TX -->|"XA insert"| DB[("Learning PostgreSQL")]
  SQL --> DB
  Worker -->|"due tasks"| DB
  Index -->|"state and mappings"| DB
  Index -.->|"live HTTP"| KB["WeKnora"]
```

[Routing](../infrastructure/nginx/default.conf) keeps the two business APIs separate. [Review](../services/review-service/src/main/java/hub/Tutor.java) forwards the caller's bearer token to Learning to obtain access or sources. Learning owns membership, file bytes and the mapping to external documents. Review has its own database. Swagger can call Learning directly during the isolated demonstration.

### Figure 2 · Learning database

```mermaid
erDiagram
    users |o--o{ courses : owns
    users ||--o{ members : joins
    courses ||--o{ members : includes
    courses |o--o{ notes : contains
    users |o--o{ notes : uploads
    notes ||--o{ reactions : receives
    users ||--o{ reactions : records
    users {
      bigint id PK
      text name UK
      text hash
    }
    courses {
      bigint id PK
      text title
      bigint owner FK
      text code UK
      text kb
    }
    members {
      bigint course PK,FK
      bigint student PK,FK
    }
    notes {
      bigint id PK
      bigint course FK
      bigint author FK
      text title
      bytea content
      text state
      text remote_id
      text body
      int attempts
      timestamptz due
      timestamptz created
      timestamptz parse_deadline
    }
    reactions {
      bigint note PK,FK
      bigint student PK,FK
      text kind PK
    }
```

The [schema](../services/learning-service/src/main/resources/schema.sql) permits null owner, course and author references on the single-column foreign keys shown as optional. The normal creation and upload paths supply those IDs. The composite membership key prevents a second join. A separate unique constraint on notes(course, title) permits the same name in different courses. Reactions distinguish likes from stars and are deleted with the note.

A 10 MiB file limit bounds each upload. Storing bytes in PostgreSQL lets a rollback remove the payload with the row. The cost is larger database writes and backups. A move to object storage would require a separate strategy to handle orphaned objects.

## 5. Engineering highlights

### Figure 3 · Upload and injected failure

```mermaid
sequenceDiagram
    participant U as Member
    participant A as Notes controller
    participant Q as UploadQueue via Spring proxy
    participant T as Atomikos
    participant P as PostgreSQL
    participant J as ActiveMQ
    participant W as Worker
    U->>A: Multipart request with bearer token
    A->>P: Check membership
    A->>A: Validate file
    A->>Q: enqueue
    Q->>T: Begin JTA transaction
    Q->>P: Insert QUEUED note and bytes
    P-->>Q: Generated note ID
    Q->>J: Send ID to index.notes
    alt Test injects exception after send
        Q->>T: Roll back on unchecked exception
        T->>P: Roll back row
        T->>J: Roll back send
        Note over P,J: Independent observers see no new row or message
    else Normal commit
        Q->>T: Complete transaction
        T->>P: Prepare
        T->>J: Prepare
        T->>P: Commit
        T->>J: Commit
        par HTTP response
            Q-->>A: Return ID
            A-->>U: HTTP 200 with ID
        and Asynchronous work
            J-->>W: Deliver ID
            W->>W: Parse locally or call provider
            W->>P: Persist outcome
            W->>J: Acknowledge
        end
    end
```

[UploadQueue](../services/learning-service/src/main/java/hub/Notes.java) sends only the ID. Spring's transactional proxy coordinates the two XA resources configured in [Resources](../services/learning-service/src/main/java/hub/Resources.java). PostgreSQL permits prepared transactions. The diagram illustrates the two-phase decision, without prescribing participant order. The injected failure occurs before a normal commit. Only [TransactionTest](../services/learning-service/src/test/java/hub/TransactionTest.java) invokes the fault path directly. No HTTP request parameter enables it.

### Figure 4 · Indexing outcomes

```mermaid
stateDiagram-v2
    [*] --> QUEUED : upload committed
    QUEUED --> READY : extraction or parsing succeeded
    QUEUED --> PENDING : processing or first exception
    QUEUED --> FAILED : provider failed or deadline reached
    PENDING --> PENDING : still processing or retryable exception
    PENDING --> READY : parsing succeeded
    PENDING --> FAILED : third exception or provider failure or timeout
```

[Worker](../services/learning-service/src/main/java/hub/Worker.java) waits 1.5 seconds between poll cycles by default. An exception increments attempts and schedules a retry after ten seconds unless it is the third failure. An ordinary processing response leaves attempts unchanged and schedules another check in five seconds or at the stored deadline, whichever comes first. The default parsing budget is 600 seconds from recording the remote document ID. The next check enforces expiry.

[The indexing client](../services/learning-service/src/main/java/hub/WeKnoraClient.java) ignores complete, failed and missing rows. A deletion removes the row. A stored remote ID lets later attempts poll without another upload. A crash after the provider accepts a file but before the ID is stored can still produce a duplicate. External HTTP is outside XA. We tested rollback after sending and duplicate delivery, not recovery from a coordinator crash.

## 6. AI-assisted engineering

An initial three-account HTTP test succeeded in isolation, yet the transaction suite consumed a message left by a different test. We isolated the broker and later the transaction recovery directory so that tests could run repeatedly without clearing a developer's queue. The [five-stage record](ai4se/11-B09.md) distinguishes project decisions, AI suggestions, automated observations and outstanding human checks.
