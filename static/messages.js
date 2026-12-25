// 자료를 못 읽거나, 늦거나, 비었거나, 값이 잘못됐을 때 화면에 뜨는 말과, 그 말을 화면에 띄우는 함수를 한곳에 모았다.
// when은 언제 뜨는지, say는 화면에 뜨는 글 그대로다. { } 자리에는 날짜, 동물, 수, 링크가 들어간다.
// 첫 HTML에 들어가는 글은 build.py가, 누른 뒤에 뜨는 글은 site.js와 party.js가 여기서 읽는다.
// build.py가 아래 { }를 JSON으로 읽으므로 안에는 주석을 넣지 않는다.
const MSG = {
  "loading": { "when": "이름 자료를 읽는 동안", "say": "이름 자료를 읽고 있습니다." },
  "slow": { "when": "4초가 넘게 걸림", "say": "4초가 넘었습니다. 연결이 느린 것 같아요. 계속 읽고 있으니 조금만 기다려 주세요." },
  "fail": { "when": "이름 자료를 읽지 못했거나 20초 넘게 답이 없음. 옆에 '다시 시도' 단추가 있다", "say": "이름 자료를 읽지 못했습니다. 인터넷 연결을 확인한 뒤 다시 시도해 주세요." },
  "broken": { "when": "화면을 움직이는 파일을 받지 못함. 옆에 '다시 시도' 단추가 있다", "say": "화면을 움직이는 파일을 받지 못했어요. 아래 심사 결과는 그대로 읽을 수 있어요. 다시 시도를 누르면 심사가 열려요." },
  "empty": { "when": "찾은 이름이 하나도 없음", "say": "<b>여기 없다고 괜찮은 게 아니에요.</b> AI 답에 나온 이름 중에 없을 뿐이에요. {lists} 띄어쓰기를 빼거나 일부만 넣으면 찾을 때도 있어요." },
  "part": { "when": "그 낱말이 든, 아직 판정하지 못한 이름만 찾음", "say": "이 낱말이 든 이름만 찾았고, 아직 판정하지 못한 것들이에요. 찾으신 것 자체는 AI 답에 없을 수 있어요. <b>여기 없다고 괜찮은 게 아니에요.</b> {lists}" },
  "old": { "when": "GenRank.com API에서 새 측정을 받지 못해 자료가 9일을 넘김. 모든 쪽 맨 위", "say": "{next} 측정을 아직 받지 못했어요. 지금 보이는 것은 {week}에 잰 지난 자료예요." },
  "failed": { "when": "GenRank.com API 오류로 갱신이 실패한 바로 그날부터. 모든 쪽 맨 위", "say": "{on}에 GenRank.com API에서 새 측정을 확인하지 못했어요. 지금 보이는 것은 {week}에 잰 자료예요." },
  "lost": { "when": "없는 주소", "say": "주소가 잘렸거나, 새 측정에서 빠진 이름이라 쪽이 없어졌어요. <b>쪽이 없다고 괜찮은 이름이라는 뜻은 아니에요.</b>" },
  "badlist": { "when": "받은 목록 주소가 잘못됐거나 잘림", "say": "공유 주소가 잘못됐거나 중간에 잘렸습니다. 보낸 분께 주소를 다시 받아 주세요. 이 기기에 있던 목록은 그대로입니다." },
  "badlink": { "when": "질문과 항목 쪽에서 주소 뒤의 몸무게가 잘못됨", "say": "공유 주소가 잘못됐습니다. 보낸 분께 다시 받아 주세요." },
  "badparty": { "when": "받은 심사 주소가 잘못됐거나 오래됨", "say": "공유 주소가 잘못됐거나 오래됐어요. 이번 회차를 보여 드려요." },
  "tilt": { "when": "기울기 센서가 없거나, 사용을 거절했거나, 1.5초 동안 값이 오지 않음. 단추와 밀기는 그대로 됨", "say": "지금은 기울이기를 쓸 수 없어요. 단추로 골라 주세요." },
  "blocked": { "when": "브라우저가 저장을 막음", "say": "이 브라우저가 저장을 막고 있습니다. 창을 닫으면 목록이 사라지니, 아래 버튼으로 목록 주소를 보내 두세요." },
  "unsaved": { "when": "저장이 막힌 채로 목록에 담음", "say": "담았지만 이 브라우저가 저장을 막고 있어, 창을 닫으면 사라집니다." },
  "kg": { "when": "몸무게가 범위 밖", "say": "{who} 몸무게는 {low}~{high}kg으로 넣어 주세요." },
  "stop": { "when": "몸무게가 범위 밖일 때 이어서", "say": "고칠 때까지 계산을 멈췄어요." },
  "much": { "when": "먹은 양이 범위 밖", "say": "먹은 양은 0보다 크고 1000 이하인 수로 넣어 주세요. 고칠 때까지 계산을 멈췄어요. 병원에 말할 문장은 양을 모른다고 적어 그대로 복사할 수 있어요." },
  "cacao": { "when": "카카오 %가 1~100 밖", "say": "카카오 %는 1~100으로 넣어 주세요. 고칠 때까지 계산하지 않아요. 문장은 카카오 함량을 모른다고 적어 그대로 복사할 수 있어요." }
};

/** 이름 찾기 칸 아래에 loading, slow, fail, empty, part 가운데 하나만 보인다. 빈 이름이면 모두 숨긴다. */
function showState(name) { $$("#load [data-s]").forEach((p) => (p.hidden = p.dataset.s !== name)); }

/** 자료를 읽는다. 4초가 넘으면 '느림', 20초가 넘거나 끊기거나 HTTP 오류면 '실패'와 '다시 시도'를 띄우고 null을 돌려준다. */
async function readOrTell(url) {
  showState("loading");
  const stop = new AbortController(), slow = setTimeout(() => showState("slow"), 4000), late = setTimeout(() => stop.abort(), 20000);
  try {
    const r = await fetch(url, { signal: stop.signal });
    if (!r.ok) throw new Error(r.status);
    return await r.json();
  } catch (e) {
    showState("fail");
    return null;
  } finally { clearTimeout(slow); clearTimeout(late); }
}

/** 갱신이 실패했으면(failed는 실패한 날) 바로, 실패 기록이 없어도 자료가 9일을 넘기면 모든 쪽 맨 위에 띄운다. 측정일은 일요일, 갱신은 월요일이다. */
function showOld(week, failed) {
  const d = new Date(`${week}T00:00:00`), ko = (d) => `${d.getMonth() + 1}월 ${d.getDate()}일`, was = ko(d);
  const late = Date.now() >= d.getTime() + 9 * 864e5;
  $("#old").hidden = !late && !failed;
  if ($("#old").hidden) return;
  d.setDate(d.getDate() + 7);
  $("#old").innerHTML = `${(late ? MSG.old.say : MSG.failed.say).replace("{next}", ko(d)).replace("{on}", failed ? ko(new Date(`${failed}T00:00:00`)) : "").replace("{week}", was)} <a href="https://www.genrank.com/ko-kr" rel="noopener">GenRank.com에서 최신 답 보기</a>`;
}

/** 받은 주소가 잘못됐을 때. 홈에서는 목록 칸에, 다른 쪽에서는 아래에 잠깐 띄운다. */
function showBadLink() {
  if ($("#s-badlink")) { $("#s-badlink").hidden = false; $("#my").scrollIntoView(); } else toast(MSG.badlink.say);
}
