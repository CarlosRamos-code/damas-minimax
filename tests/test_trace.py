from damas.board import posicao_inicial
from damas.search import buscar
from damas.trace import Gravador, carregar, gravar


def test_ida_e_volta_do_trace(tmp_path):
    gravador = Gravador()
    buscar(posicao_inicial(), 4, on_event=gravador)
    caminho = tmp_path / "traces" / "busca.json"
    gravar(gravador.eventos, caminho)
    assert carregar(caminho) == gravador.eventos


def test_trace_vazio(tmp_path):
    caminho = tmp_path / "vazio.json"
    gravar([], caminho)
    assert carregar(caminho) == []
