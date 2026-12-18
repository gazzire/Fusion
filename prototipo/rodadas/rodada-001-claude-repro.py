import sys, json, tempfile, os
from pathlib import Path
from pathlib import Path
F=str(Path(__file__).resolve().parent.parent)
sys.path.insert(0,F); sys.path.insert(0,F+"/adaptadores")
import motor, juiz
from adaptadores import base
from adaptadores.muse_estado import AgenteMuseEstado
import claude_api
sem=json.load(open(F+"/sementes/semente-001-fusion.json"))
S=base.AgenteSimulado

print("F1 simulado:", motor.rodar(sem,{n:S(n) for n in("claude","gemini","muse")})["estado"])

class Teimoso(S):
    def atacar(self,a): return {"reproducao":"confia em mim","declaracao":""}
r=motor.rodar(sem,{"claude":S("c"),"gemini":Teimoso("g"),"muse":S("m")})
print("F2 reproducao nao verificada:", r["estado"], len(r["rodadas"]), "rodadas")

class MuseEsconde(S):
    def construir(self,*a):
        c=super().construir(*a); c["casos_escondidos"]=[]; return c
    def corrigir(self,c,e): c["casos_escondidos"]=[]; return c
print("F3 escondido nas maos da Muse:", juiz.conjunto_escondido({"casos_escondidos":[]}))
r=motor.rodar(sem,{"claude":S("c"),"gemini":S("g"),"muse":MuseEsconde("m")})
print("   motor:", r["estado"], r["conjunto_escondido"])

class Contador(S):
    n=0
    def arquitetar(self,s): Contador.n+=1; return super().arquitetar(s)
d=Path(tempfile.mkdtemp()); trilha=[]
for i in range(5):
    r=motor.rodar(sem,{"claude":Contador("c"),"gemini":S("g"),"muse":AgenteMuseEstado(d)})
    t=r.get("tarefa_muse"); trilha.append(t)
    if t: (d/f"resultado-muse-{t}.json").write_text(json.dumps({"texto":"ok","pergunta":"x","reproducao":None,"concorda":True}))
print("F4 ponte Muse, tarefas pedidas em 5 retomadas:", trilha, "| arquitetar chamado", Contador.n, "vezes")

a=claude_api.AgenteClaude(transporte=lambda p,k:{"usage":{"input_tokens":10**6,"output_tokens":10**6},"content":[{"type":"text","text":"{}"}]})
a.chave="falsa"; a._chamar("s","p")
print("F5 custo com 2M tokens:", a.uso["custo_usd"])

print("F6 juiz sobre construcao vazia:", juiz.julgar({"texto":"","pergunta":""})["estado"])
