import io
import base64
import unittest
import numpy as np
from PIL import Image
from app import app, ROOT
from engine import gaussian, bilateral, sobel, render
from lab import compare, phantom


class StudioTests(unittest.TestCase):
    def test_filter_invariants(self):
        a=np.full((13,17),.35,np.float32)
        np.testing.assert_allclose(gaussian(a,1.4),a,atol=1e-6)
        np.testing.assert_allclose(sobel(a),0,atol=1e-6)
        edge=np.zeros((20,20,3),np.float32)
        edge[:,10:]=1
        np.testing.assert_allclose(bilateral(edge),edge,atol=1e-4)
        self.assertGreater(sobel(edge[:,:,0]).max(),0.9)

    def test_render(self):
        client=app.test_client()
        for name in ['land.png','circuit.png','phantom.dcm']:
            data=(ROOT/'static'/name).read_bytes()
            for style in ['pencil','ink','water','toon']:
                with self.subTest(name=name,style=style):
                    r=client.post('/render',data={'image':(io.BytesIO(data),name),'style':style,'export':'1'})
                    self.assertEqual(r.status_code,200)
                    img=Image.open(io.BytesIO(r.data))
                    self.assertEqual(img.size,(960,620))
                    self.assertGreater(np.array(img).std(),4)

    def test_preview_and_export(self):
        buf=io.BytesIO()
        Image.new('RGB',(1200,60),'orange').save(buf,'PNG')
        for stage in ['gray','smooth','edges','result','original']:
            for full in ('0','1'):
                r=app.test_client().post('/render',data={'image':(io.BytesIO(buf.getvalue()),'test.png'),'export':full,'stage':stage,'format':'JPEG'})
                self.assertEqual(r.status_code,200)
                img=Image.open(io.BytesIO(r.data))
                self.assertEqual(img.format,'JPEG')
                self.assertEqual(img.width,1200 if full=='1' else 1000)

    def test_invalid(self):
        r=app.test_client().post('/render',data={'image':(io.BytesIO(b'invalid'),'bad.png')})
        self.assertEqual(r.status_code,400)

    def test_lab_native_pixels(self):
        image, _, _ = phantom()
        for style, x, y in [('pencil', .5, .5), ('ink', 0, 1), ('water', 1, 0), ('toon', .4, .7)]:
            with self.subTest(style=style):
                result = compare(image, x, y, 80, style, .9, 3)
                left, top, w, h = result['roi']
                expected = render(image, style, .9, 3).crop((left, top, left+w, top+h))
                actual = Image.open(io.BytesIO(base64.b64decode(result['images']['art'])))
                np.testing.assert_array_equal(actual, expected)

    def test_lab_experiment(self):
        client = app.test_client()
        data = {'mode':'phantom'}
        first = client.post('/lab', data=data).get_json()
        second = client.post('/lab', data=data).get_json()
        self.assertEqual(first['scores'], second['scores'])
        score = first['scores']
        self.assertLess(score['gauss']['noise'], score['input']['noise'])
        self.assertLess(score['bilat']['noise'], score['input']['noise'])
        self.assertGreater(score['bilat']['contrast'], score['gauss']['contrast'])
        buffer = io.BytesIO()
        Image.new('RGB', (1, 2)).save(buffer, 'PNG')
        buffer.seek(0)
        tiny = client.post('/lab', data={'image':(buffer, 'tiny.png')}).get_json()
        self.assertEqual(tiny['roi'], [0, 0, 1, 2])
        self.assertEqual(tiny['scores'], {})
        self.assertEqual(client.post('/lab', data={'mode':'phantom','size':'100000'}).status_code, 400)

if __name__=='__main__':
    unittest.main()
