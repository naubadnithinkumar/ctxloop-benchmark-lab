import {test} from "node:test"; import assert from "node:assert/strict"; import {total} from "./pricing.js";
test("existing discounts",()=>{assert.equal(total(10000,{employee:true}),8000);assert.equal(total(10000,{promo:true}),9000);assert.equal(total(10000),10000);});
