// Real consumers from the exact isolated native closures. No external requests.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import path from 'node:path';
import * as esm from 'css-what';
const req=createRequire(path.join(process.cwd(),'package.json'));
const cjs=req('css-what');
const label=process.argv[2];assert(['red','ren'].includes(label));
let assertions=0;function eq(a,b){assert.deepEqual(a,b);assertions++}
const html='<main><ul id="items"><li id="a" class="item featured" data-code="Alpha"><span>Alpha</span></li><li id="b" class="item"><span>Beta</span></li><li id="c" class="item hidden" data-code="alpha">Gamma</li><li id="d" class="item" data-code="delta">Delta</li><li id="e" class="item">Beta</li></ul><p id="outside">Outside</p></main>';
const required=['parse','stringify','isTraversal','SelectorType'];
for(const name of required){eq(typeof cjs[name],typeof esm[name]);eq(typeof cjs[name],name==='SelectorType'?'object':'function')}
const selectors=[
 ['#a',['a']],['.featured',['a']],['li.item',['a','b','c','d','e']],
 ['#items > li',['a','b','c','d','e']],['main li',['a','b','c','d','e']],
 ['#a + li',['b']],['#b ~ li',['c','d','e']],
 ['li[data-code]',['a','c','d']],['li[data-code="alpha" i]',['a','c']],
 ['li[data-code="alpha"]',['c']],['li[data-code^="d"]',['d']],
 ['li:not(.hidden)',['a','b','d','e']],['li:nth-child(2n+1)',['a','c','e']],
 ['li:first-child',['a']],['li:last-child',['e']],['li:has(span)',['a','b']],
 ['li:contains("Beta")',['b','e']],['li:is(.featured,.hidden)',['a','c']],
 ['li#e, li#a',['a','e']],['li:nth-last-child(2)',['d']]
];
const results=[],parser_roundtrips=[];
let query,alternate,first,extra={};
if(label==='red'){
  const $=req('cheerio').load(html),css=req('css-select'),cs=req('cheerio-select');
  const ids=x=>Array.from(x,n=>n.attribs?.id);
  query=s=>ids($(s));alternate=s=>[ids(css.selectAll(s,$.root()[0])),ids(cs.select(s,$.root()[0]))];
  first=s=>$(s).first().attr('id')??null;
  for(const [s,e] of [['li:eq(2)',['c']],['li:odd',['b','d']],['li:even',['a','c','e']],['li:first',['a']],['li:last',['e']]]){const a=query(s),b=ids(cs.select(s,$.root()[0]));eq(a,e);eq(b,e);extra[s]=a}
}else{
  const parser=req('node-html-parser'),r=parser.parse(html);
  query=s=>r.querySelectorAll(s).map(n=>n.getAttribute('id'));
  first=s=>r.querySelector(s)?.getAttribute('id')??null;
  const h=r.querySelector('#a');eq(h.text,'Alpha');eq(h.getAttribute('data-code'),'Alpha');
  eq(r.querySelector('#missing'),null);
  const links=parser.parse('<ul><li><a href="/pkg/one">One</a></li><li><a href="/pkg/two">Two</a></li></ul>');
  extra.links=links.querySelectorAll('li > a[href]').map(x=>[x.getAttribute('href'),x.text]);
  eq(extra.links,[['/pkg/one','One'],['/pkg/two','Two']]);
}
for(const [s,e] of selectors){
  const a=cjs.parse(s),b=esm.parse(s);eq(a,b);eq(cjs.parse(cjs.stringify(a)),a);eq(esm.parse(esm.stringify(b)),b);
  const actual=query(s);eq(actual,e);eq(first(s),e[0]??null);
  if(alternate)for(const v of alternate(s))eq(v,e);
  results.push([s,actual]);parser_roundtrips.push([s,a,cjs.stringify(a)]);
}
for(const s of ['[','li[','div,,span']){assert.throws(()=>cjs.parse(s));assertions++;assert.throws(()=>esm.parse(s));assertions++}
eq(cjs.parse('ul > li')[0].map(cjs.isTraversal),[false,true,false]);
console.log(JSON.stringify({version:req('css-what/package.json').version,node:process.version,label,assertions,required,results,parser_roundtrips,extra}));
