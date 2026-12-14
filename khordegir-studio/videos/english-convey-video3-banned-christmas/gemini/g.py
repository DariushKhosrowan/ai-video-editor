import json,sys,subprocess,time,pathlib
def call(prompt_file,out_prefix,temp=0.9,json_mode=False):
    prompt=pathlib.Path(prompt_file).read_text()
    req={"contents":[{"role":"user","parts":[{"text":prompt}]}],
         "generationConfig":{"temperature":temp,"maxOutputTokens":60000,"thinkingConfig":{"thinkingLevel":"high"}}}
    if json_mode: req["generationConfig"]["responseMimeType"]="application/json"
    pathlib.Path(out_prefix+'.req.json').write_text(json.dumps(req,ensure_ascii=False))
    for a in range(5):
        r=subprocess.run(['curl','-s','-m','600','-X','POST','https://generativelanguage.googleapis.com/v1beta/models/gemini-3-flash-preview:generateContent','-H','Content-Type: application/json','-d','@'+out_prefix+'.req.json'],capture_output=True,text=True)
        try:
            d=json.loads(r.stdout); txt=''.join(p.get('text','') for p in d['candidates'][0]['content']['parts'] if not p.get('thought'))
            pathlib.Path(out_prefix+'.raw.json').write_text(r.stdout); pathlib.Path(out_prefix+'.out.md').write_text(txt)
            print('ok',len(txt),d.get('usageMetadata')); return
        except Exception as e:
            print('retry',a,r.stdout[:300],r.stderr[:200]); time.sleep(8*(a+1))
call(sys.argv[1],sys.argv[2],float(sys.argv[3]) if len(sys.argv)>3 else 0.9, len(sys.argv)>4)
