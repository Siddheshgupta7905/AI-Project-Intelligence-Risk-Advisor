import re

def _sentences(text):
    return [re.sub(r"\s+", " ", x).strip(" -•*\t") for x in re.split(r"(?<=[.!?])\s+|\n+", text) if len(x.strip()) > 18]


def _records(documents):
    for doc in documents:
        section = ''
        lines=doc['text'].splitlines()
        if doc['source_file'].lower().endswith('.pdf'):
            merged=[]
            for raw in lines:
                line=raw.strip()
                if not line or line=='•': continue
                if merged and not re.match(r'^(?:\[Page|\d+\. |[A-Za-z][^:]{0,90}:)',line) and not merged[-1].endswith(('.',':')) and not merged[-1].startswith('[Page'):
                    merged[-1]+=' '+line
                else: merged.append(line)
            lines=merged
        for raw in lines:
            line=raw.strip(' •-\t')
            if not line: continue
            if re.match(r'^\d+\. [A-Z &/()0-9]+$',line) or line.endswith(':') and line.upper()==line:
                section=line.lower(); continue
            yield doc['source_file'], section, line


def _fields(line):
    return dict(re.findall(r'(?:^Record -> |; )([A-Za-z_]+): (.*?)(?=; [A-Za-z_]+: |$)',line))


