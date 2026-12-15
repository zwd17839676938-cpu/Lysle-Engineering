// Run from the exact reconstructed fixture, in a disconnected nonroot namespace.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import path from 'node:path';
import * as esm from 'css-what';
const req=createRequire(path.join(process.cwd(),'package.json'));
const cjs=req('css-what'),cheerio=req('cheerio'),css=req('css-select'),cs=req('cheerio-select');
const html='<main><ul id="items"><li id="a" class="item featured" data-code="Alpha"><span>Alpha</span></li><li id="b" class="item"><span>Beta</span></li><li id="c" class="item hidden" data-code="alpha">Gamma</li><li id="d" class="item" data-code="delta">Delta</li><li id="e" class="item">Beta</li></ul><p id="outside">Outside</p></main>';
const $=cheerio.load(html);
const ids=x=>Array.from(x,n=>n.attribs?.id);
let assertions=0;
function eq(a,b){assert.deepEqual(a,b);assertions++;}
const required=['parse','stringify','isTraversal','SelectorType'];
for(const name of required){eq(typeof cjs[name],typeof esm[name]);eq(typeof cjs[name],name==='SelectorType'?'object':'function');}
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
for(const [selector,expected] of selectors){
  const first=cjs.parse(selector),second=esm.parse(selector);
  eq(first,second);
  eq(cjs.parse(cjs.stringify(first)),first);
  eq(esm.parse(esm.stringify(second)),second);
  const a=ids($(selector)),b=ids(css.selectAll(selector,$.root()[0])),c=ids(cs.select(selector,$.root()[0]));
  eq(a,expected);eq(b,expected);eq(c,expected);
  results.push({selector,cheerio:a,css_select:b,cheerio_select:c});
  parser_roundtrips.push({selector,ast:first,serialized:cjs.stringify(first)});
}
for(const [selector,expected] of [['li:eq(2)',['c']],['li:odd',['b','d']],['li:even',['a','c','e']],['li:first',['a']],['li:last',['e']]]){
  const a=ids($(selector)),b=ids(cs.select(selector,$.root()[0]));eq(a,expected);eq(b,expected);results.push({selector,cheerio:a,cheerio_select:b});
}
for(const invalid of ['[','li[','div,,span']){
  assert.throws(()=>cjs.parse(invalid));assertions++;assert.throws(()=>esm.parse(invalid));assertions++;
}
const parsed=cjs.parse('ul > li')[0];eq(parsed.map(cjs.isTraversal),[false,true,false]);
console.log(JSON.stringify({version:req('css-what/package.json').version,node:process.version,assertions,required_exports:required,cjs_and_esm:true,results,parser_roundtrips}));
