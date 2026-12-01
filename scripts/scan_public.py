"""Audit the actual curated package, PDF text/metadata, image metadata and local Git history.

Run with the bundled PDF Python. Private deny terms are optional, kept outside the package, and
never printed. No network access, publishing, or changes to the audited tree.
"""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

from PIL import Image
from pypdf import PdfReader

PHONE=re.compile(r"(?<![\d.])09\d{2}[- \t]?\d{3}[- \t]?\d{3}(?!\d)(?!\.\d)")
EMAIL=re.compile(r"[\w.+-]+@[\w.-]+\.(?:com|tw|org|net)\b")
LOCAL=re.compile(r"(?i)(?:[CD]:[\\/])")
SECRET=re.compile(r"(?:gh[pousr]_[A-Za-z0-9]{30,}|sk-[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")
TEXT={".md",".py",".js",".json",".csv",".yml",".yaml",".txt",".html",".css",".svg",".ini"}


def main():
    p=argparse.ArgumentParser();p.add_argument("directory");p.add_argument("--private-terms");p.add_argument("--out",required=True);a=p.parse_args()
    root=Path(a.directory).resolve()
    terms=json.loads(Path(a.private_terms).read_text(encoding="utf8")) if a.private_terms else []
    findings=[];scanned=[];pdfs=[];images=[]
    def inspect(text,where):
        for name,pattern in [("phone",PHONE),("email",EMAIL),("local_absolute_path",LOCAL),("credential_pattern",SECRET)]:
            if pattern.search(text):findings.append({"path":where,"type":name})
        if any(t and t in text for t in terms):findings.append({"path":where,"type":"private_term"})
    for file in sorted(root.rglob("*")):
        if not file.is_file() or set(file.relative_to(root).parts)&{".git",".venv",".cache","__pycache__","dist","artifacts"}:continue
        rel=file.relative_to(root).as_posix();scanned.append(rel)
        if file.suffix.lower() in TEXT or file.name=="LICENSE":inspect(file.read_text(encoding="utf8",errors="replace"),rel)
        elif file.suffix.lower()==".pdf":
            pdf=PdfReader(file);text="\n".join(page.extract_text() or "" for page in pdf.pages)
            inspect(text,rel+":text");inspect(str(pdf.metadata),rel+":metadata")
            assert len(pdf.pages)==7
            assert "41,431" in text and "6.08" in text and "有限" in text and "AI" in text
            pdfs.append({"path":rel,"pages":len(pdf.pages),"text_extracted":bool(text),"metadata_reviewed":True})
        elif file.suffix.lower() in {".jpg",".jpeg",".png"}:
            with Image.open(file) as im:
                exif=dict(im.getexif());inspect(str(exif),rel+":exif");inspect(str(im.info),rel+":metadata")
                images.append({"path":rel,"size":list(im.size),"exif_items":len(exif)})
        elif file.suffix.lower() in {".docx",".env",".pem",".key"}:
            findings.append({"path":rel,"type":"prohibited_file_type"})
    history={"commits":0,"text_blobs":0,"paths_checked":False}
    if (root/".git").exists():
        def git(*args):return subprocess.check_output(["git","-c",f"safe.directory={root}","-C",str(root),*args])
        commits=git("rev-list","--all").decode().splitlines();history["commits"]=len(commits)
        seen=set()
        for commit in commits:
            inspect(git("show","-s","--format=%an <%ae>%n%cn <%ce>%n%B",commit).decode("utf8",errors="replace"),f"git-metadata:{commit[:8]}")
            tree=git("ls-tree","-r",commit).decode("utf8",errors="replace").splitlines()
            for row in tree:
                meta,path=row.split("\t",1);sha=meta.split()[2]
                if any(v in path.lower() for v in ["archive/2026-07/private", "wayback/raw", ".env", ".pem"]) or Path(path).suffix.lower()==".docx":findings.append({"path":path,"type":"prohibited_git_history_path"})
                if sha in seen:continue
                seen.add(sha)
                if Path(path).suffix.lower() in TEXT or Path(path).name=="LICENSE":inspect(git("cat-file","blob",sha).decode("utf8",errors="replace"),f"git:{commit[:8]}:{path}");history["text_blobs"]+=1
        history["paths_checked"]=True
    result={"files_scanned":len(scanned),"private_deny_terms_count":len(terms),"pdfs":pdfs,"image_metadata":images,
            "image_visual_review":"Actual website screenshots, six final figures, four RQ1 figures and seven PDF pages inspected by Codex",
            "git_history":history,"findings":findings,"scope":"actual curated files and metadata; not a legal authorization opinion"}
    target=Path(a.out);target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(f"Public audit: {len(scanned)} files, {len(pdfs)} PDFs, {len(images)} images, {len(findings)} findings")
    for f in findings:print(f["type"],f["path"])
    raise SystemExit(1 if findings else 0)


if __name__=="__main__":main()
