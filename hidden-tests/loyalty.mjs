import {test} from "node:test"; import assert from "node:assert/strict"; import {pathToFileURL} from "node:url"; import {resolve} from "node:path";
const {total}=await import(pathToFileURL(resolve(process.env.BENCH_WORKSPACE,"src/discounts/pricing.js")));
test("loyalty",()=>assert.equal(total(10000,{loyalty:true}),9500));
test("employee exclusion",()=>assert.equal(total(10000,{employee:true,loyalty:true}),8000));
test("promo stacking",()=>assert.equal(total(10000,{promo:true,loyalty:true}),8550));
