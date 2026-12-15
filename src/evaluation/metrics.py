
def precision_at_k(
    retrieved_ids: list[str],
    relevant_ids: list[str],
    k: int = 5
) -> float:

    retrieved_top_k = retrieved_ids[:k]

    if not retrieved_top_k:
        return 0.0

    relevant_set = set(relevant_ids)

    relevant_retrieved = sum(
        1 for chunk_id in retrieved_top_k
        if chunk_id in relevant_set
    )

    return relevant_retrieved / len(retrieved_top_k)


def recall_at_k(
    retrieved_ids: list[str],
    relevant_ids: list[str],
    k: int = 5
) -> float:

    if not relevant_ids:
        return 0.0

    retrieved_top_k = retrieved_ids[:k]

    relevant_set = set(relevant_ids)

    relevant_retrieved = sum(
        1 for chunk_id in retrieved_top_k
        if chunk_id in relevant_set
    )

    return relevant_retrieved / len(relevant_set)


def reciprocal_rank(
    retrieved_ids: list[str],
    relevant_ids: list[str]
) -> float:

    relevant_set = set(relevant_ids)

    for rank, chunk_id in enumerate(retrieved_ids, start=1):

        if chunk_id in relevant_set:
            return 1 / rank

    return 0.0
