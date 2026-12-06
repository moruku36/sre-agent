import math


_ALLOWED_INSTANCES = frozenset({
    "example-instance-a",
    "example-instance-b",
})


def ingest(db, requested, payload):
    if not isinstance(requested, str) or requested not in _ALLOWED_INSTANCES:
        raise ValueError("Requested instance is not allowlisted")

    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, list) or not data:
        raise ValueError("Payload data must be a nonempty list")

    rows = []
    for series in data:
        if not isinstance(series, dict):
            raise ValueError("Each series must be an object")

        dimensions = series.get("dimensions")
        resource_id = dimensions.get("resourceId") if isinstance(dimensions, dict) else None
        if not isinstance(resource_id, str) or resource_id != requested:
            raise ValueError("Series resourceId is missing or does not match the requested instance")

        if series.get("name") != "CpuUtilization" or series.get("namespace") != "oci_computeagent":
            raise ValueError("Unexpected metric name or namespace")

        datapoints = series.get("aggregated-datapoints")
        if not isinstance(datapoints, list):
            raise ValueError("Series aggregated-datapoints must be a list")

        for point in datapoints:
            if not isinstance(point, dict):
                raise ValueError("Each datapoint must be an object")

            timestamp = point.get("timestamp")
            value = point.get("value")
            if not isinstance(timestamp, str) or not timestamp:
                raise ValueError("Datapoint timestamp must be a nonempty string")
            if type(value) not in (int, float) or (
                type(value) is float and not math.isfinite(value)
            ):
                raise ValueError("Datapoint value must be a finite number")

            rows.append((resource_id, timestamp, value))

    db.execute("BEGIN IMMEDIATE")
    try:
        db.executemany(
            "INSERT INTO observations (instance, ts, value) VALUES (?, ?, ?)",
            rows,
        )
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise