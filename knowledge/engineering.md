# Engineering | 2026-12-20

## Discovery and user-centred delivery
https://www.gov.uk/service-manual/service-standard
Identify the underlying task, eligible users and assisted channels. Include excluded and disabled users in research with informed consent. Map the end-to-end journey across organisations and test the riskiest assumptions with small prototypes. Define baseline completion, error and satisfaction measures with owners. Agree evidence for moving from discovery to alpha, beta and live where required. Show how findings change backlog decisions.

## Architecture decisions and boundaries
https://www.gov.uk/guidance/the-technology-code-of-practice
Start with user need, domain boundaries, data ownership, dependencies, quality attributes and team capability. Compare reuse, buy and build. Record the decision, rejected options, operational costs, security implications and review triggers in an architecture decision record. Supply context and container diagrams, trust boundaries, failure paths and interface owners. For public services map the relevant Technology Code of Practice criteria and any required assurance.

## Modularity and distributed systems
https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html
Prefer cohesive modules with explicit interfaces and dependency rules. A modular monolith can simplify transactions, operations and testing for a small team. Extract services when independent scale, failure containment, compliance or release ownership justifies network, deployment and consistency costs. Avoid shared database writes across autonomous services. Use bounded timeouts, capped retries with jitter for safe operations, bulkheads and load shedding. Test partial failures and retry storms.

## API contracts and compatibility
https://www.gov.uk/guidance/gds-api-technical-and-data-standards
Identify consumers before selecting REST, events, GraphQL or RPC. Publish a machine-readable contract, examples and error semantics. Cover authentication, object-level authorisation, input validation, pagination, rate limits and audit. Prefer additive compatible changes with consumer tests. Track real usage before retiring versions, announce migration and sunset windows and test rollback. Define idempotency behaviour for retried writes.

## Events and consistency
https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html
Document ordering scope, duplicates, retention and replay semantics. When state and message publication must agree, consider a transactional outbox with monitored dispatch. Use deduplication keys and idempotent handlers. Define compensation or reconciliation for partial workflows and a safe dead-letter recovery process. Set lag alarms and test poison messages, schema evolution and replay. Explain where delayed consistency is acceptable to users.

## Cloud architecture and shared responsibility
https://www.ncsc.gov.uk/collection/cloud/the-cloud-security-principles
Classify information and map trust boundaries, residency, administrative access and supplier dependencies. Agree provider versus customer controls for identity, network, encryption, keys, audit, tenant isolation and recovery. Segment environments, restrict outbound access and prefer short-lived workload identities. Show evidence from access reviews and configuration tests. Compare managed services with portability, operational skill and exit requirements.

## Secure development lifecycle
https://csrc.nist.gov/projects/ssdf
Define security roles, training, asset inventory and acceptance criteria before coding. Threat-model abuse cases and trust boundaries. Review high-risk changes independently and automate secret detection, dependency checks, static analysis and security tests. Set severity-based triage, remediation ownership and exception expiry. Record root causes and prevention after incidents. Map controls to the buyer's specified framework and supply evidence of operation.

## Application security verification
https://owasp.org/www-project-application-security-verification-standard/
Agree a versioned ASVS scope and assurance level. Map requirements to design controls, tests and retained evidence. Include session expiry, server-side authorisation for every object and action, safe output encoding, validation, file handling and safe errors. Check tenant boundaries with negative tests and use an independent assessment where required. Keep Cyber Essentials, ISO certifications and product assurance distinct. Confirm scope, holder and validity.

## Build provenance and software supply chain
https://slsa.dev/spec/
Pin dependencies and base images, review updates, restrict build credentials and isolate runners. Generate a software bill of materials and provenance linked to the reviewed source revision and immutable artifact. Verify signatures against trusted identities before promotion. Reuse the same tested artifact across environments. Include revocation, emergency patching and rollback drills. Claim a SLSA level only after validating every applicable requirement.

## Test strategy and engineering quality
https://martinfowler.com/articles/practical-test-pyramid.html
Prioritise by impact and likelihood. Use fast unit tests for domain invariants, contract tests at consumer boundaries, integration tests with realistic dependencies and a small end-to-end suite for critical journeys. Include exploratory, security, accessibility, performance and recovery tests. Use synthetic data by default. Track flaky tests and escaped defects, with an owner for fixes. Line coverage alone cannot demonstrate behaviour.

## Continuous delivery and DORA measurement
https://dora.dev/guides/dora-metrics-four-keys/
Keep changes small, review them quickly and integrate frequently. Build once, run reproducible checks and promote incrementally. Define rollback and roll-forward criteria. Measure change lead time, deployment frequency, failed deployment recovery time, change fail rate and deployment rework rate per service. Use trends to find constraints, alongside quality, user outcomes and team feedback. Avoid individual targets and raw comparisons across unlike services.

## Availability, reliability and service levels
https://sre.google/sre-book/table-of-contents/
Define critical journeys, operating hours, dependencies and failure modes. Specify each service level indicator as good events divided by valid events over a named window, including exclusions and data source. Agree objectives, use an error budget to guide releases and page on actionable burn rates. Distinguish engineering targets from contractual service levels and remedies. Quantify design assumptions. Replicas or Kubernetes alone cannot guarantee availability.

## Disaster recovery and continuity testing
https://sre.google/sre-book/table-of-contents/
Derive recovery time objective (maximum acceptable recovery duration) and recovery point objective (acceptable data loss in time) from business impact analysis. Identify dependent identity, DNS, keys and third-party services. Select backup isolation, retention and replication against credible failure scenarios. Practise clean restores, regional failover, reconciliation and failback. Record achieved times and data loss, remediation owners and retest dates. Replication can propagate corruption.

## Observability and incident response
https://opentelemetry.io/docs/concepts/signals/
Instrument a user journey with correlated traces, metrics and structured logs. Protect tokens and personal data, set retention and cardinality budgets and sample traces deliberately. Tie alert conditions to user impact. Name incident command, technical and communication roles, severity triggers, updates and service recovery criteria. Rehearse escalation and runbooks. Publish learning reviews with tracked actions and evidence that fixes worked.

## Capacity and performance engineering
https://sre.google/sre-book/table-of-contents/
Agree demand profiles, concurrency, payload sizes, growth and peak events. Define percentile latency and throughput targets per journey alongside error rates. Test representative data volumes and dependencies under ramp, spike, soak and failure. Locate saturation, validate queue limits, backpressure, autoscaling delay and graceful degradation. Record headroom and cost per successful request. Average response time can hide tail failures.

## Data ownership, quality and migration
https://www.gov.uk/government/publications/the-government-data-quality-framework/the-government-data-quality-framework
Assign data owners and stewards. Catalogue provenance, contracts, retention and definitions. Profile completeness, uniqueness, consistency, timeliness, validity and accuracy against business tolerances. Rehearse mappings and exception handling on a safe sample. Reconcile counts, totals and user-visible behaviour. Obtain owner approval against cutover thresholds. Rehearse rollback, including writes since cutover, before retiring legacy copies.

## Incremental legacy modernisation
https://www.gov.uk/guidance/the-technology-code-of-practice
Map interfaces, licences, critical jobs and undocumented behaviour. Capture characterisation tests and baseline service measures. Compare retention, replacement and incremental migration. Route a small vertical slice through a stable facade, reconcile old and new outcomes and preserve a rollback path. Limit dual operation, name the system of record and set measurable decommissioning criteria including archive access and cost removal.

## Infrastructure as code and container operations
https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html
Version infrastructure definitions, review plans and apply policy checks before deployment. Isolate state securely and detect drift. For containers define resource limits, least privilege, read-only filesystems, network boundaries and probes with different readiness and liveness roles. Test scaling and graceful termination. Justify orchestration overhead against a managed service. Rebuild an environment from source to verify repeatability.

## Accessible and inclusive design
https://www.gov.uk/guidance/accessibility-requirements-for-public-sector-websites-and-apps
Check applicable regulations, exceptions and contractual standards. For UK public sector web services target WCAG 2.2 AA where applicable and plan for the accessibility statement. Test semantics, focus order, keyboard paths, reflow, zoom, colour contrast, labels, errors and accessible documents. Combine automation with assistive technology and disabled user research. Assign owners, publish known limitations, provide alternatives and retest fixes.

## Multidisciplinary team and governance
https://www.gov.uk/service-manual/service-standard
Name accountable product, delivery, technical, operations, design and research leads. Explain buyer decision rights and escalation paths. Maintain a prioritised backlog with outcome hypotheses, acceptance tests and a definition of done. Demonstrate increments, manage dependencies, limit work in progress and review risks with owners. Use pairing, rotations and buyer-run demonstrations to verify transfer of skills. Provide contingency for critical roles.

## Sustainability and FinOps
https://sci.greensoftware.foundation/
Choose a meaningful unit such as a completed transaction. Define measurement boundary, operational energy, grid intensity and allocated embodied impact. Record baseline method and uncertainty. Reduce idle capacity, tune queries and avoid unnecessary retention. Test environmental and cost benefits against resilience and latency. Tag resources by owner, set spend alerts and review unit economics against demand. Avoid unverified carbon savings claims.

## Responsible AI and retrieval evaluation
https://www.nist.gov/itl/ai-risk-management-framework
Define the intended decision and accountable human. Record data rights, provenance and retention. Isolate untrusted document text from instructions and restrict retrieval by tenant and purpose before ranking. Measure retrieval recall, unsupported claims, citation correctness, abstention, bias and latency on a representative held-out set. Include adversarial documents and inaccessible sources. Document model changes, rollback and manual fallback. A second pass using the same weights can repeat the first error.
