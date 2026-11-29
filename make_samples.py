"""Tạo ảnh nghiệm thu độc lập, không sử dụng ảnh của ba bài mẫu."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage, generate_uid

root = Path(__file__).resolve().parent / "static"
w, h = 960, 620
x, y = np.meshgrid(np.linspace(-1,1,w), np.linspace(-1,1,h))
sky = np.stack([184+38*y,204+25*y,213+12*y], axis=-1)
im = Image.fromarray(sky.astype("uint8"))
draw = ImageDraw.Draw(im)
draw.ellipse((675,72,767,164),fill="#fff0bd")
for n, color in enumerate(["#829ca2","#5a7981","#344f59"]):
    ridge = 260+n*72 + 57*np.sin((x[0]+n)*4)+29*np.sin(x[0]*9+n)
    draw.polygon([(0,h)]+list(zip(range(w),ridge.astype(int)))+[(w,h)], fill=color)
for i in range(45):
    px=(i*83)%w
    py=482+(i*47)%145
    s=12+(i*7)%22
    draw.polygon([(px,py-2*s),(px-s,py),(px+s,py)],fill="#243d3b")
im.save(root/"land.png")
im = Image.new("RGB",(w,h),"#204c43")
draw=ImageDraw.Draw(im)
for i in range(19):
    yy=60+i*28
    draw.line([(0,yy),(150,yy),(196,yy-46),(360,yy-46)],fill="#d3b167",width=4)
    draw.ellipse((180,yy-50,190,yy-40),fill="#f4db9d")
for cx,cy in [(420,240),(690,320),(215,480)]:
    for k in range(-47,48,10):
        draw.line((cx+k,cy-80,cx+k,cy+80), fill="#a6b7af",width=5)
    draw.rounded_rectangle((cx-65,cy-65,cx+65,cy+65),8,fill="#242a2b",outline="#81877a",width=3)
    draw.ellipse((cx-49,cy-49,cx-37,cy-37), fill="#cccaba")
im.save(root/"circuit.png")
a = np.zeros_like(x)
for cx,cy,rx,ry,value in [(0,0,.63,.91,.78),(0,.01,.58,.85,.31),(-.23,.02,.12,.32,.11),(.22,.01,.13,.31,.13),(.04,-.43,.16,.09,.57),(0,.58,.09,.11,.67)]:
    a[((x-cx)/rx)**2+((y-cy)/ry)**2<1]=value
a=np.clip(a+np.random.default_rng(32).normal(0,.012,a.shape),0,1)
Image.fromarray(np.uint8(255*a)).save(root/"phantom.png")
meta=FileMetaDataset()
meta.TransferSyntaxUID=ExplicitVRLittleEndian
meta.MediaStorageSOPClassUID=SecondaryCaptureImageStorage
meta.MediaStorageSOPInstanceUID=generate_uid()
ds=FileDataset(None,{},file_meta=meta,preamble=bytes(128))
ds.SOPClassUID=meta.MediaStorageSOPClassUID
ds.SOPInstanceUID=meta.MediaStorageSOPInstanceUID
ds.Rows,ds.Columns=a.shape
ds.SamplesPerPixel=1
ds.PhotometricInterpretation="MONOCHROME2"
ds.BitsAllocated,ds.BitsStored,ds.HighBit=16,12,11
ds.PixelRepresentation=0
ds.PixelData=np.rint(a*4095).astype("<u2").tobytes()
ds.save_as(root/"phantom.dcm",enforce_file_format=True)
