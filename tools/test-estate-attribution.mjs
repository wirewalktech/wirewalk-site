#!/usr/bin/env node
// Isolated tests: fetch is mocked; no Wirewalk counter writes are made.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash, webcrypto } from "node:crypto";
import { runInNewContext } from "node:vm";
import { TextEncoder } from "node:util";

const source = readFileSync(new URL("../assets/js/estate-traffic.js", import.meta.url), "utf8");
const workerLabel = /^[a-z][a-z0-9]{1,14}\.[a-z0-9_-]{1,24}$/;
const id = route => "www.article-" + createHash("sha256").update(route).digest("hex").slice(0, 16);
const article = "/writing/petsc-ksp-preconditioner-convergence-scaling/";
const secret = "secret-reader-identifier";
const expectedEndpoint = "https://wirewalk-orders.wirewalk-upload.workers.dev/event";

async function simulate({
  path = "/", host = "www.wirewalk.com", protocol = "https:", referrer = "",
  articleType = "", canonical, family, gpc, dnt, windowDnt, msDnt,
  robots = [], duplicate = false, prerender = false, crypto = true, missingFetch = false, clicks = []
} = {}) {
  const requests = [], digests = [];
  let listener;
  const fetch = (url, options) => {
    requests.push({ url, options });
    return Promise.resolve({ ok: true });
  };
  const doc = {
    referrer, prerendering: prerender,
    addEventListener: (type, cb, options) => { assert.equal(type, "click"); assert(options.capture && options.passive); listener = cb; },
    querySelectorAll: selector => {
      assert.equal(selector, 'meta[name="robots"]');
      return robots.map(content => ({ content }));
    },
    querySelector: selector => {
      if (selector === 'link[rel="canonical"]' && canonical) return { href: canonical };
      if (selector === 'meta[property="og:type"]' && articleType) return { content: articleType };
      if (selector === 'meta[name="wirewalk-application-family"]' && family) return { content: family };
      return null;
    }
  };
  const win = {
    doNotTrack: windowDnt,
    fetch: missingFetch ? undefined : fetch,
    crypto: crypto ? { subtle: { digest(...args) {
      const promise = webcrypto.subtle.digest(...args);
      digests.push(promise); return promise;
    } } } : undefined
  };
  const context = {
    window: win, navigator: { globalPrivacyControl: gpc, doNotTrack: dnt, msDoNotTrack: msDnt },
    location: { protocol, hostname: host, pathname: path, search: "?secret=" + secret, hash: "#" + secret },
    document: doc, fetch, URL, TextEncoder, Uint8Array,
  };
  const ctx = runInNewContext(source, context);
  if (duplicate) runInNewContext(source, context);
  for (const click of clicks) listener?.({isTrusted: click.trusted !== false, target: {closest: () => click.href ? {href: click.href} : null}});
  await Promise.all(digests);
  await new Promise(resolve => setImmediate(resolve));
  const names = [];
  for (const { url, options } of requests) {
    assert.equal(url, expectedEndpoint);
    assert.equal(options.method, "POST");
    assert.equal(options.credentials, "omit");
    assert.equal(options.referrerPolicy, "no-referrer");
    assert.equal(options.keepalive, true);
    assert.equal(options.mode, "cors");
    assert.equal(options.headers["Content-Type"], "text/plain;charset=UTF-8");
    const body = JSON.parse(options.body);
    assert.deepEqual(Object.keys(body), ["name"]);
    assert.match(body.name, workerLabel);
    assert(!options.body.includes(secret));
    names.push(body.name);
  }
  assert.equal(names.length, new Set(names).size, "duplicate label");
  return names.sort();
}
const cases = [
  ["link intents", {path:"/applications/",clicks:[{href:"https://www.wirewalk.com/assets/lab-tools/file.py?x="+secret},{href:"https://www.wirewalk.com/applications/scientific-computing/feeds/numba.xml"},{href:"https://www.wirewalk.com/subscribe/"},{href:"https://www.wirewalk.com/contact/"},{href:"https://www.wirewalk.com/lab/"},{href:"https://www.wirewalk.com"+article},{href:"https://www.wirewalk.com/applications/scientific-computing/"},{href:"https://feedmail.org/subscriptions/new?url="+secret},{href:"https://slack.com/help/articles/218688467-Add-RSS-feeds-to-Slack"},{href:"https://evil.example/"+secret},{href:"https://www.wirewalk.com/private/"+secret},{href:"https://www.wirewalk.com/feed.xml",trusted:false}]}, ["www.page-applications","www.apphub-index","www.src-apps-unknown","www.intent-download","www.intent-feed","www.intent-subscribe","www.intent-contact","www.intent-labs","www.intent-appguide","www.intent-appfamily","www.intent-email","www.intent-slack"]],
  ["GPC blocks intents", {gpc:true,clicks:[{href:"https://www.wirewalk.com/feed.xml"}]}, []],
  ["hosted labs block intents", {path:"/lab/cluster-simulator/",clicks:[{href:"https://www.wirewalk.com/feed.xml"}]}, ["www.page-labs"]],
  ["private contact blocks intents", {path:"/contact/",clicks:[{href:"https://www.wirewalk.com/subscribe/"}]}, []],
  ["home unknown", {}, ["www.page-home", "www.src-home-unknown"]],
  ["collection google", {path:"/applications/",referrer:"https://www.google.com/search?q="+secret},
    ["www.page-applications","www.apphub-index","www.src-apps-search"]],
  ["family alias", {path:"/applications/commercial-simulation/index.html",referrer:"https://www.wirewalk.com/writing/?x="+secret},
    ["www.page-applications","www.apphub-commercial","www.src-apps-same-site"]],
  ["architecture", {path:"/applications/architecture-optimization",referrer:"https://ai.wirewalk.com/topics/"+secret},
    ["www.page-applications","www.apphub-arch","www.src-apps-sister"]],
  ["simulation", {path:"/applications/open-scientific-applications/",referrer:"https://www.linkedin.com/feed/?id="+secret},
    ["www.page-applications","www.apphub-simulation","www.src-apps-social"]],
  ["science", {path:"/applications/scientific-computing/",referrer:"https://news.ycombinator.com/item?id="+secret},
    ["www.page-applications","www.apphub-science","www.src-apps-community"]],
  ["application article", {path:article,articleType:"article",family:"open-scientific-applications",canonical:"https://www.wirewalk.com"+article,referrer:"https://chatgpt.com/c/"+secret},
    ["www.page-writing","www.appread-simulation",id(article),"www.src-appread-assistant"]],
  ["article without family", {path:article,articleType:"article",canonical:"https://www.wirewalk.com"+article,referrer:"https://mail.google.com/mail/u/0/#"+secret},
    ["www.page-writing",id(article),"www.src-writing-mail"]],
  ["unknown family", {path:article,articleType:"article",canonical:"https://www.wirewalk.com"+article,family:secret},
    ["www.page-writing",id(article),"www.src-writing-unknown"]],
  ["no crypto", {path:article,articleType:"article",canonical:"https://www.wirewalk.com"+article,family:"scientific-computing",crypto:false},
    ["www.page-writing","www.appread-science","www.src-appread-unknown"]],
  ["unpublished route", {path:"/applications/private/"+secret}, []],
  ["forged canonical", {path:article,articleType:"article",canonical:"https://evil.example"+article,family:"scientific-computing"},
    ["www.page-writing","www.src-writing-unknown"]],
  ["canonical mismatch", {path:article,articleType:"article",canonical:"https://www.wirewalk.com/writing/"+secret+"/"},
    ["www.page-writing","www.src-writing-unknown"]],
  ["canonical query blocked", {path:article,articleType:"article",canonical:"https://www.wirewalk.com"+article+"?secret="+secret},
    ["www.page-writing","www.src-writing-unknown"]],
  ["writing index", {path:"/writing/"}, ["www.page-writing","www.src-writing-unknown"]],
  ["search spoof", {referrer:"https://www.google.com.attacker.example/"+secret}, ["www.page-home","www.src-home-referral"]],
  ["unknown referrer protocol", {referrer:"file:///private/"+secret}, ["www.page-home","www.src-home-unknown"]],
  ["unparseable referrer", {referrer:secret}, ["www.page-home","www.src-home-unknown"]],
  ["subscribe information", {path:"/subscribe/",referrer:"https://www.bing.com/search?q="+secret},
    ["www.page-subscribe","www.src-subscribe-search"]],
  ["authenticated labs unchanged", {path:"/lab/cluster-simulator/",referrer:"https://www.google.com/search?q="+secret},
    ["www.page-labs"]],
  ["private contact", {path:"/contact/"}, []],
  ["portal route", {path:"/portal/account/"+secret}, []],
  ["other site", {host:"ai.wirewalk.com",path:"/writing/",referrer:"https://www.google.com/"}, ["ai.page-writing"]],
  ["other host", {host:"wirewalk.com"}, []],
  ["foreign host", {host:"www.wirewalk.com.attacker.example"}, []],
  ["http", {protocol:"http:"}, []],
  ["GPC", {gpc:true,path:article,canonical:"https://www.wirewalk.com"+article,articleType:"article"}, []],
  ["DNT 1", {dnt:"1",path:"/applications/"}, []],
  ["DNT yes", {windowDnt:"yes"}, []],
  ["MS DNT", {msDnt:"1"}, []],
  ["noindex", {robots:["follow, NOINDEX"],path:article}, []],
  ["robots none", {robots:["none"]}, []],
  ["duplicate script", {duplicate:true,path:"/applications/"}, ["www.page-applications","www.apphub-index","www.src-apps-unknown"]],
  ["no fetch", {missingFetch:true}, []],
  ["prerender retains only preceding page count", {prerender:true,path:"/applications/"}, ["www.page-applications"]],
];
for (const [name, input, expected] of cases) {
  assert.deepEqual(await simulate(input), expected.sort(), name);
  console.log("PASS", name);
}
console.log(cases.length + " isolated attribution cases passed; no network requests");
