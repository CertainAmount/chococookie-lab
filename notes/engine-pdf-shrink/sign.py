#!/usr/bin/env python3
"""시험용 인증서로 서명한 PDF를 압축하고 나눈 뒤 서명이 남는지 본다.
사용: python3 sign.py <여러 쪽짜리 PDF> <빈 작업 폴더>   도구: pyhanko, pypdf, pikepdf, Ghostscript, poppler(pdfsig, pdfseparate), openssl"""
import subprocess, sys
from pathlib import Path
import pikepdf
from pypdf import PdfReader, PdfWriter
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.sign import signers
src, d = Path(sys.argv[1]).resolve(), Path(sys.argv[2]); run = lambda *a: subprocess.run(a, cwd=d, check=True, capture_output=True, text=True).stdout
run('openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', 'k.pem', '-out', 'c.pem', '-days', '30', '-subj', '/CN=Test Signer')
with open(src, 'rb') as f, open(d / 'signed.pdf', 'wb') as o:
    signers.sign_pdf(IncrementalPdfFileWriter(f), signers.PdfSignatureMetadata(field_name='Sig1'), signer=signers.SimpleSigner.load(str(d / 'k.pem'), str(d / 'c.pem')), output=o)
run('gs', '-q', '-dNOPAUSE', '-dBATCH', '-sDEVICE=pdfwrite', '-dPDFSETTINGS=/ebook', '-sOutputFile=compressed-gs.pdf', 'signed.pdf')
run('pdfseparate', '-f', '1', '-l', '1', 'signed.pdf', 'split-poppler.pdf')
with pikepdf.open(d / 'signed.pdf') as a:
    b = pikepdf.new(); b.pages.append(a.pages[0]); b.save(d / 'split-pikepdf.pdf'); a.save(d / 'resave-pikepdf.pdf')
w = PdfWriter(); w.add_page(PdfReader(d / 'signed.pdf').pages[0]); w.write(d / 'split-pypdf.pdf')
for n in ('signed', 'compressed-gs', 'split-poppler', 'split-pikepdf', 'split-pypdf', 'resave-pikepdf'):
    t = subprocess.run(['pdfsig', '-nocert', n + '.pdf'], cwd=d, capture_output=True, text=True); t = t.stdout + t.stderr
    print(n, '|', next((l.split(':', 1)[1].strip() for l in t.splitlines() if 'Signature Validation' in l), '서명 없음'))
