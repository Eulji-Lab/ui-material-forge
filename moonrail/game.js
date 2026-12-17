(function () {
  'use strict';

  const routes = Object.freeze([
    {
      id: 0, name: '달등대', recipient: '등대지기 루', subject: '조개 편지',
      letter: '조개를 귀에 대니 동생이 부르는 노래가 들려요. 오늘은 저도 따라 불러 봤어요.', reward: 120
    },
    {
      id: 1, name: '노을풍차', recipient: '제빵사 모모', subject: '밀 이삭 한 줌',
      letter: '고향 밀을 조금 섞었더니 부엌에 할머니 댁 냄새가 나요. 첫 빵은 기관사님 몫이에요.', reward: 150
    },
    {
      id: 2, name: '눈꽃마을', recipient: '목동 유키', subject: '빨간 목도리',
      letter: '막내 양에게 둘러 줬어요. 눈밭 저 끝에서도 빨간 점이 폴짝폴짝 뛰는 게 보여요!', reward: 180
    },
    {
      id: 3, name: '별빛천문대', recipient: '천문학자 린', subject: '별자리 그림',
      letter: '아이들이 그린 고양이자리를 찾았어요. 꼬리 끝 별이 열차를 따라 반짝이네요.', reward: 160
    },
    {
      id: 4, name: '구름항구', recipient: '비행사 피오', subject: '종이 나침반',
      letter: '바늘이 늘 집을 가리키네요. 오늘은 구름 아래로 내려가 함께 저녁을 먹어야겠어요.', reward: 200
    },
    {
      id: 5, name: '반딧불숲', recipient: '숲지기 솔', subject: '작은 유리종',
      letter: '종을 한 번 울리니 숲의 불빛들이 모여들었어요. 돌아가는 철길을 따라 줄지어서요.', reward: 190
    }
  ].map(Object.freeze));

  function create() {
    const delivered = [];
    const pending = routes.map(route => route.id);
    let coins = 0;

    return Object.freeze({
      get day() { return Math.min(delivered.length + 1, routes.length); },
      get coins() { return coins; },
      get delivered() { return delivered.slice(); },
      get offers() { return pending.slice(0, 3); },
      get finished() { return pending.length === 0; },
      deliver(id) {
        const index = pending.indexOf(id);
        if (index < 0 || index >= 3) return false;
        pending.splice(index, 1);
        delivered.push(id);
        coins += routes[id].reward;
        return true;
      }
    });
  }

  const Rail = Object.freeze({ routes, create });
  if (typeof window !== 'undefined') window.Rail = Rail;
  if (typeof module !== 'undefined' && module.exports) module.exports = Rail;
})();
