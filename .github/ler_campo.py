"""Foto diária do Controle de Execução em Campo (apontadores) para o 3D público.

Lê o Firestore (projeto kz-planejamento-e-custos), documento
obras/wsf3/controle-de-atividades_conteudo/campo-compartilhado, com a conta de serviço do segredo FIREBASE_SA,
e grava campo.json = {salvoEm, lido, base}. O arquivo é público: "base" leva só os campos que o 3D usa (ver reduzir). Só reescreve o arquivo se a base mudou (o "lido" sozinho não gera commit).
O 3D usa esta foto quando quem abre não está logado no Portal KZ.
"""
import json, os, datetime, pathlib
from google.oauth2 import service_account
from google.cloud import firestore


def reduzir(base):
    """Só o que o 3D público usa, campo a campo: o que não está listado aqui não é publicado."""
    dados = base.get("dados") or {}

    def etapas(reg):   # datas de cada etapa, sem valores, autores ou textos
        return {k: {c: v[c] for c in ("inicio", "data") if v.get(c)}
                for k, v in (reg or {}).items()
                if isinstance(v, dict) and (v.get("inicio") or v.get("data"))}

    return {"dados": {
        "registros": [{"id": r["id"], "reg": etapas(r.get("reg")), "pendencia": bool(r.get("pendencia"))}
                      for r in dados.get("registros") or [] if r.get("id")],
        "bancoElementos": [{k: e.get(k) or "" for k in ("id", "tipo", "status")}
                           for e in dados.get("bancoElementos") or [] if e.get("id")],
    }}


if not os.environ.get("FIREBASE_SA", "").strip():
    raise SystemExit("O segredo FIREBASE_SA não está cadastrado em Settings > Secrets and variables > Actions deste repositório.")
info = json.loads(os.environ["FIREBASE_SA"])
cred = service_account.Credentials.from_service_account_info(info)
db = firestore.Client(project=info["project_id"], credentials=cred)
doc = db.document("obras/wsf3/controle-de-atividades_conteudo/campo-compartilhado").get()
if not doc.exists:
    raise SystemExit("base dos apontadores não encontrada")
x = doc.to_dict()
base = json.loads(x["conteudo"])
sv = x.get("salvoEm") or base.get("salvoEm")
if hasattr(sv, "isoformat"):
    sv = sv.isoformat()
base = reduzir(base)
arq = pathlib.Path("campo.json")
if arq.exists():
    ant = json.loads(arq.read_text(encoding="utf-8"))
    if ant.get("base") == base and ant.get("salvoEm") == sv:
        print("sem mudança na base de campo"); raise SystemExit(0)
agora = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
arq.write_text(json.dumps({"salvoEm": sv, "lido": agora, "base": base}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"campo.json gravado: {len((base.get('dados') or {}).get('registros') or [])} registros, base salva em {sv}")
