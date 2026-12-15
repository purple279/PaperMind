from src.chunking.chunker import chunk_pdf

chunks = chunk_pdf(
    "data/papers/attention-is-all-you-need.pdf"
)

print("Total chunks:", len(chunks))

for chunk in chunks[:5]:
    print("\n--------------------")
    print("ID:", chunk["chunk_id"])
    print("Section:", chunk["section"])
    print("Pages:", chunk["page_start"], "-", chunk["page_end"])
    print("Tokens:", chunk["token_count"])
    print(chunk["text"][:500])

print("\nCHUNK QUALITY REPORT")

print("Total chunks:", len(chunks))

print("Chunks below 100 tokens:",
      sum(c["token_count"] < 100 for c in chunks))

print("Chunks above 400 tokens:",
      sum(c["token_count"] > 400 for c in chunks))

print("Unknown sections:",
      sum(c["section"] == "Unknown" for c in chunks))

print("Unique sections:",
      len(set(c["section"] for c in chunks)))

print("\nSMALL CHUNKS")

for chunk in chunks:
    if chunk["token_count"] < 100:
        print("\nID:", chunk["chunk_id"])
        print("Section:", chunk["section"])
        print("Tokens:", chunk["token_count"])
        print("Text:", chunk["text"][:300])

print("\nOVERSIZED CHUNKS")

for chunk in chunks:
    if chunk["token_count"] > 400:
        print("\nID:", chunk["chunk_id"])
        print("Section:", chunk["section"])
        print("Tokens:", chunk["token_count"])
        print("Text:", chunk["text"][:500])

print("\nOVERSIZED CHUNK METADATA")

for chunk in chunks:
    if chunk["token_count"] > 400:
        print("\nID:", chunk["chunk_id"])
        print("Section:", chunk["section"])
        print("Pages:", chunk["page_start"], "-", chunk["page_end"])
        print("Content types:", chunk["content_types"])
        print("Element IDs:", chunk["element_ids"])

print("\nTABLE CHUNK INSPECTION")

for chunk in chunks:
    if "table" in chunk["content_types"]:
        print("\nChunk:", chunk["chunk_id"])
        print("Section:", chunk["section"])
        print("Pages:", chunk["page_start"], "-", chunk["page_end"])
        print("Tokens:", chunk["token_count"])
        print("Table content:")
        print(chunk["text"][:1000])
