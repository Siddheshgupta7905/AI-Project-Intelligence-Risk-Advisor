"""Overlapping text chunks with source metadata; keep CSV rows together."""
def split_text(text, chunk_size=750, overlap=120):
    if chunk_size < 100 or not 0 <= overlap < chunk_size:
        raise ValueError('Invalid chunk size/overlap')
    text=text.strip(); chunks=[]; start=0
    while start < len(text):
        end=min(start+chunk_size,len(text))
        if end < len(text):
            boundary=max(text.rfind('\n',start+chunk_size//2,end),text.rfind(' ',start+chunk_size//2,end))
            if boundary>start+overlap: end=boundary
        chunks.append(text[start:end].strip())
        if end==len(text): break
        start=end-overlap
    return [c for c in chunks if c]

def chunk_document(doc, chunk_size=750, overlap=120):
    if doc['source_file'].lower().endswith(('.csv','.xlsx','.xls')):
        pieces=[]; batch=[]; size=0
        for line in doc['text'].splitlines():
            if batch and size+len(line)+1>chunk_size:
                pieces.append('\n'.join(batch)); batch=[]; size=0
            batch.append(line); size+=len(line)+1
        if batch: pieces.append('\n'.join(batch))
    else:
        pieces=split_text(doc['text'],chunk_size,overlap)
    return [{'chunk_id':f"{doc['content_hash']}_{i+1}", 'source_file':doc['source_file'], 'doc_type':doc['doc_type'], 'doc_date':doc['doc_date'], 'raw_text':p, 'formatted_text':f"[Source: {doc['source_file']} | Type: {doc['doc_type']} | Date: {doc['doc_date']} | Chunk {i+1}]\n{p}"} for i,p in enumerate(pieces) if p]
