"""Regression: an idle browser TCP connection must not block other requests."""
import json,socket,urllib.request
BASE='http://127.0.0.1:4180'
def main():
    with socket.create_connection(('127.0.0.1',4180),timeout=3)as idle:
        # Leave the first connection open without sending HTTP request headers.
        for _ in range(3):
            with urllib.request.urlopen(BASE+'/api/health',timeout=3)as response:
                assert json.load(response)['status']=='ready'
        request=urllib.request.Request(BASE+'/api/example',data=b'{}',headers={'Content-Type':'application/json'},method='POST')
        with urllib.request.urlopen(request,timeout=60)as response:
            prediction=json.load(response)['prediction']
            assert prediction['status']=='experimental_prediction'
            print('PASS: an idle TCP connection does not block health or actual prediction; coverage',prediction['coveragePct'])
if __name__=='__main__':main()
