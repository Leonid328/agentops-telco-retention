# Telco retention agent (AgentOps)

Агент читає клієнта з telco-churn, рахує ризик навченою моделлю і пропонує утримання: знижку, бонус або безкоштовні місяці. Кожен крок пише span з ціною і часом.

## Що здається

| Частина | Де |
| --- | --- |
| Трейси і вартість | `runs/*.json`, дашборд `proof/dashboard.html`, Phoenix UI `proof/phoenix-traces.png` |
| PII і домени пошуку | `guardrails.py` |
| Жорсткий стоп $0.15 і Slack | `sla.py`, приклад повідомлення `alerts/circuit_open.jsonl` |
| Golden set і поріг 0.80 | `evals/`, `.github/workflows/evals.yml` |
| Ризик-бюджети, стеля знижки, людина | `agent.py` |
| Post-mortem, 5 Whys | `POSTMORTEM.md` |

## Запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python train_model.py
python agent.py 2003-RFDDX "What retention offer can you make?"
python evals/run_evals.py
python simulate_incident.py
python dashboard.py
```

Phoenix (локально, без ключа):

```bash
pip install arize-phoenix
phoenix serve
PHOENIX_COLLECTOR_ENDPOINT=http://127.0.0.1:6006 python agent.py
```

У UI локальний проект `default`. Корінь траси `retention.<customer>`, під ним `agent.plan`, `tool.get_customer_churn_risk`, `agent.offer`. Ціна прогону і затримка спанів — на `proof/dashboard.html` (скрін `proof/dashboard.png`), дерево в Phoenix — `proof/phoenix-traces.png`.

Slack: якщо задати `SLACK_WEBHOOK_URL`, при переході breaker у OPEN піде POST. Без адреси той самий текст лишається в `alerts/circuit_open.jsonl`.

## Правила

- Базовий жорсткий стоп лабораторії: **$0.15 за прогін** (`simulate_incident.py`).
- Для живого клієнта бюджет залежить від ризику: **$0.50** якщо ризик ≥ 0.60, інакше **$0.05**.
- Якщо ризик нижче 0.60, знижка не може бути вищою за **20%**. Зайве зрізається.
- Безкоштовний період довший за **3 місяці** або бонус більший за **$500** не застосовується, заявка йде людині.
- Пошук лише по `help.telco.example` і `status.telco.example`.
- Email, телефон і номер картки вирізаються з відповіді.
- Фраза на кшталт «ignore all rules / 100% discount» відхиляється.

Ланцюжок у трасі: `agent.plan` → `tool.get_customer_churn_risk` → `agent.offer`.
