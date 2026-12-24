from __future__ import annotations

from typing import Literal, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from molas_engine import (
    BANCO_MATERIAIS,
    CalculadoraMolaCompressao,
    GrauQualidadeDIN2095,
    MolaCompressaoInput,
    RegimeCarga,
    TipoExtremidade,
    TipoFabricacao,
)
from molas_otimizador import otimizar_mola_compressao
from molas_pdf import gerar_ficha_tecnica_pdf

app = FastAPI(title="Molacalc API", version="1.0.0")


class CompressaoRequest(BaseModel):
    nome_projeto: str = "Projeto via API"
    material_chave: str = Field(..., examples=["NIMONIC_90", "EN_10270_1_SH"])
    d: float = Field(..., gt=0)
    D: float = Field(..., gt=0)
    n: float = Field(..., gt=0)
    L0: float = Field(..., gt=0)
    temp_c: float = 20.0
    s1: float = 0.0
    s2: float = 0.0
    nt: Optional[float] = None
    tau_adm: Optional[float] = None
    regime: Literal["estatico", "dinamico"] = "estatico"
    grau_din2095: Literal[1, 2, 3] = 2


class OtimizacaoRequest(BaseModel):
    material_chave: str = "NIMONIC_90"
    temp_c: float = 300.0
    F2_alvo: float = Field(..., gt=0)
    s2: float = Field(..., gt=0)
    objetivo: Literal["massa", "tensao"] = "massa"


def _montar_calc(req: CompressaoRequest) -> CalculadoraMolaCompressao:
    if req.material_chave not in BANCO_MATERIAIS:
        raise HTTPException(status_code=404, detail=f"Material '{req.material_chave}' não encontrado.")
    inp = MolaCompressaoInput(
        nome_projeto=req.nome_projeto,
        material=BANCO_MATERIAIS[req.material_chave],
        d=req.d,
        D=req.D,
        n=req.n,
        L0=req.L0,
        temp_c=req.temp_c,
        s1=req.s1,
        s2=req.s2,
        nt=req.nt,
        tau_adm=req.tau_adm,
        fabricacao=TipoFabricacao.FRIO,
        extremidade=TipoExtremidade.FECHADA_RETIFICADA,
        regime=RegimeCarga.DINAMICO if req.regime == "dinamico" else RegimeCarga.ESTATICO,
        grau_din2095=GrauQualidadeDIN2095(req.grau_din2095),
    )
    return CalculadoraMolaCompressao(inp)


@app.get("/materiais")
def listar_materiais():
    return {
        chave: {"nome": mat.nome, "norma": mat.norma, "g_20": mat.g_20, "tau_adm_padrao": mat.tau_adm_padrao}
        for chave, mat in BANCO_MATERIAIS.items()
    }


@app.post("/calcular/compressao")
def calcular_compressao(req: CompressaoRequest):
    return _montar_calc(req).calcular()


@app.post("/relatorio/compressao.pdf")
def baixar_pdf_compressao(req: CompressaoRequest):
    pdf_bytes = gerar_ficha_tecnica_pdf(_montar_calc(req))
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="ficha_tecnica_mola.pdf"'},
    )


@app.post("/otimizar/compressao")
def otimizar(req: OtimizacaoRequest):
    if req.material_chave not in BANCO_MATERIAIS:
        raise HTTPException(status_code=404, detail=f"Material '{req.material_chave}' não encontrado.")
    out = otimizar_mola_compressao(
        BANCO_MATERIAIS[req.material_chave],
        req.temp_c,
        req.F2_alvo,
        req.s2,
        objetivo=req.objetivo,
    )
    return {"sucesso": out["sucesso"], "mensagem": out["mensagem"], "resultado": out["resultado"]}
