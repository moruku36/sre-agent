# Offline metric response binding

This SQLite example binds each synthetic CPU series to the requested example instance before storing observations. A missing or mismatched identifier rejects the whole response, including empty series. A duplicate (instance, timestamp) rolls back the batch. Zero is a valid reading.

Run from the repository root: `python3 -m unittest discover -s examples/response_binding`. The test creates the schema in memory. Call ingest on a connection without an active transaction. Only the two example identifiers are supported. This is not a cloud collector: the payload is synthetic; no provider, time window, replay policy, or authenticity is verified.
