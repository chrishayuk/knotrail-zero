// Alternate Playwright driver for hosts where the older Python bundle fails at launch.
const { firefox } = require("playwright-core")
const path = require("node:path"), fs = require("node:fs")
const root = path.join(__dirname,"v1")
const server = require("node:http").createServer((req,res)=>{
 const name = new URL(req.url,"http://localhost").pathname
 const file=path.resolve(root,'.'+name)
 if (!file.startsWith(root+path.sep)||!fs.existsSync(file)||!fs.statSync(file).isFile()){res.writeHead(404);return res.end()}
 const mime={'.js':'application/javascript','.wasm':'application/wasm','.json':'application/json','.html':'text/html'}
 res.setHeader('Content-Type',mime[path.extname(file)]||'application/octet-stream')
 res.end(fs.readFileSync(file))
})
server.listen(0,'127.0.0.1',async()=>{
 let b
 try{
 b=await firefox.launch({timeout:60000})
 const pg=await b.newPage()
 await pg.goto('http://127.0.0.1:'+server.address().port+'/index.html')
 const rows=JSON.parse(fs.readFileSync(path.join(__dirname,'local/parity.json')))
 await pg.evaluate(async()=>{const lib=await import('/othello.js');window.e=await lib.createEngine();const v=await import('/verify.js');window.run=v.verify;v.edges(window.e)})
 let n=0
 for(let i=0;i<rows.length;i+=128)n+=await pg.evaluate(t=>window.run(window.e,t),rows.slice(i,i+128))
 await pg.click('#check')
 await pg.waitForFunction(()=>document.getElementById('result').textContent.includes('286 checks passed'))
 console.log({version:b.version(),decisions:n})
 }catch(e){console.error(e);process.exitCode=1}finally{if(b)await b.close(); server.close()}
})
