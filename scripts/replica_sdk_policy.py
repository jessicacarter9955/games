"""Pure SDK failure detection: failed requests AND HTTP error responses."""
from urllib.parse import urlsplit

def sdk_dependency(failed_paths, http_error_paths):
    return any("/crazygames-sdk-v" in path or "/sdk_bundle/" in path
               for path in failed_paths + http_error_paths)

def trace_paths(doc):
    def extract(rows,errors_only=False):
        if not isinstance(rows,list):return []
        result=[]
        for row in rows[:20000]:
            if not isinstance(row,dict):continue
            if errors_only and (type(row.get("status")) is not int or not 400<=row["status"]<=599):continue
            url=row.get("url")
            if not isinstance(url,str) or len(url)>4096:continue
            try:path=urlsplit(url).path
            except ValueError:continue
            if path.startswith("/"):result.append(path)
        return result
    return extract(doc.get("failed_requests")),extract(doc.get("requests"),True)+extract(doc.get("resources"),True)
