#!/usr/bin/env node
/*
 * 업데이트 내역 생성: git log(main 전체) + 손으로 쓴 seed(.github/changelog-seed.js) → data/changelog.js
 * - 커밋 1개 = 항목 1개 { title: 커밋 제목, items: 본문 글머리표 줄들 }, 날짜는 한국 시간 기준
 * - 본문이 비면 바뀐 파일로 요약 한 줄, .github/ 만 바뀐 커밋은 제외
 * 실행: node .github/scripts/build-changelog.js   (저장소 루트, 전체 히스토리 필요)
 */
"use strict";
const { execFileSync } = require("child_process");
const fs = require("fs");
const vm = require("vm");

const SEED = ".github/changelog-seed.js";
const OUT = "data/changelog.js";
const git = args => execFileSync("git", args, { encoding: "utf8", maxBuffer: 1 << 28 });

// 날짜(한국 시간) 문자열
const kstDate = epochSec => new Date((Number(epochSec) + 9 * 3600) * 1000).toISOString().slice(0, 10);

// 본문이 비었을 때 바뀐 파일 → 요약 문구 (null = 요약에서 제외)
function fileLabel(f) {
  if (f === "data/changelog.js" || f.startsWith(".github/")) return null;
  if (f === "data/catalog.js") return "제품 내용 수정";
  if (f.startsWith("assets/") || f === "index.html") return "화면 디자인·기능 수정";
  if (f === "data/config.js") return "사이트 설정 수정";
  if (f.startsWith("images/")) return "이미지 수정";
  return null;
}

// 커밋 메시지 속 내부 자료명·인명은 화면에 그대로 내보내지 않음 (사내·외부 업체 공유 페이지)
const SANITIZE = [[/SKU 시트 1차 정리본으로/g, "1차 정리본으로"], [/S&OP 마스터 기준/g, "제품 운영 상태 기준"], [/\(CS 템플릿\)/g, ""]];
const clean = s => SANITIZE.reduce((t, [re, to]) => t.replace(re, to), s);

function bodyItems(body) {
  return body.split("\n").map(s => s.trim().replace(/^[-*•]\s+/, "")).filter(s => s && !/^Co-Authored-By:/i.test(s));   // 공동 작성자 서명 줄은 화면에서 뺌
}

function readSeed() {
  if (!fs.existsSync(SEED)) return [];
  const ctx = { window: {} };
  vm.runInNewContext(fs.readFileSync(SEED, "utf8"), ctx);
  return ctx.window.CHANGELOG || [];
}

function buildAuto() {
  const RS = "\u001e", US = "\u001f";
  const raw = git(["log", "main", `--format=${RS}%H${US}%ct${US}%s${US}%b`]);
  const entries = [];
  for (const chunk of raw.split(RS).filter(c => c.trim())) {
    const [hash, ct, subject, body = ""] = chunk.split(US);
    const files = git(["show", "--name-only", "--format=", hash]).split("\n").map(s => s.trim()).filter(Boolean);
    if (files.length && files.every(f => f.startsWith(".github/"))) continue; // 배포 설정만 바뀐 커밋
    let items = bodyItems(body);
    let title = subject.trim();
    // 제목 뒤 빈 줄 없이 글머리표를 이어 쓴 커밋은 git이 한 줄로 합침 → '제목 - 항목 - 항목' 을 다시 나눔
    if (!items.length && /\s-\s/.test(title)) [title, ...items] = title.split(/\s+-\s+/);
    if (!items.length) {
      const labels = [...new Set(files.map(fileLabel).filter(Boolean))];
      if (labels.length) items = [labels.join(", ")];
    }
    entries.push({ date: kstDate(ct), group: { title: clean(title), items: items.map(clean) } });
  }
  return entries; // git log 순서 = 최신 먼저
}

// 자동 항목 + seed 를 날짜별로 합침 (같은 날짜: 자동 항목이 위, seed 가 아래)
function merge(auto, seed) {
  const byDate = new Map();
  const day = d => byDate.get(d) || byDate.set(d, { date: d, groups: [] }).get(d);
  auto.forEach(e => day(e.date).groups.push(e.group));
  seed.forEach(s => day(s.date).groups.push(...(s.groups || [])));
  return [...byDate.values()].sort((a, b) => b.date.localeCompare(a.date));
}

const result = merge(buildAuto(), readSeed());
fs.writeFileSync(OUT,
  "/* 자동 생성 파일 (.github/scripts/build-changelog.js) — 직접 고치지 말고 커밋 메시지 또는 .github/changelog-seed.js 수정 */\n" +
  "window.CHANGELOG = " + JSON.stringify(result, null, 2) + ";\n", "utf8");
console.log(`changelog: ${result.length}일, ${result.reduce((n, d) => n + d.groups.length, 0)}개 항목 → ${OUT}`);
