"""Her defteri yeni bir çekirdekte, çıktıları temizleyip sırayla çalıştırır."""
from pathlib import Path
import asyncio, sys, time
import nbformat as nb
from nbclient import NotebookClient

if sys.platform=='win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
root=Path(__file__).resolve().parent
for f in sorted((root/'notebooks').glob('*.ipynb')):
    if len(sys.argv)>1 and f.stem[-1] not in sys.argv[1:]:
        continue
    book=nb.read(f,as_version=4)
    # Komut satırı yalnız teslim tablolarını yeniler. Eğitim Jupyter'da açılır.
    first = next(c for c in book.cells if c.cell_type == 'code')
    if first.source.splitlines()[-1].strip() != 'EGITIMI_YENIDEN_CALISTIR = False':
        raise ValueError(f'{f.name}: Rapor için ilk kod hücresindeki eğitimi kapatın.')
    start=time.perf_counter()
    for c in book.cells:
        if c.cell_type=='code':
            c.execution_count=None
            c.outputs=[]
    def report(cell,cell_index,**kw):
        print(f.stem[-1],cell_index+1,round(time.perf_counter()-start),flush=True)
    print(f.name,flush=True)
    client=NotebookClient(book,timeout=600,kernel_name='python3',resources={'metadata':{'path':str(f.parent)}},
                          on_cell_executed=report,record_timing=False)
    try:
        client.execute()
    except Exception:
        dest=root/'data'/'hata_kaydi'
        dest.mkdir(parents=True,exist_ok=True)
        nb.write(book,dest/f.name)
        raise
    nb.validate(book)
    codes=[c for c in book.cells if c.cell_type=='code']
    assert [c.execution_count for c in codes]==list(range(1,len(codes)+1))
    assert not any(o.output_type=='error' for c in codes for o in c.outputs)
    assert len(codes[-1].outputs)>=2
    nb.write(book,f)
    print('OK', f.name,len(codes),codes[-1].outputs[-1].data['text/markdown'],flush=True)
