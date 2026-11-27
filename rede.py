"""
Bloqueio de rede.

Este programa não precisa de internet para nada. Como camada extra de
garantia, ao iniciar ele substitui as funções de rede do Python por versões
que sempre falham. Assim, nem por engano (ou por alguma biblioteca) o
programa consegue abrir uma conexão.
"""
import socket

_MENSAGEM = "Acesso à rede bloqueado: este programa funciona somente offline."


def _bloqueado(*_args, **_kwargs):
    raise OSError(_MENSAGEM)


class _SocketBloqueado(socket.socket):
    def __init__(self, *_args, **_kwargs):
        raise OSError(_MENSAGEM)


def bloquear_rede() -> None:
    socket.socket = _SocketBloqueado
    socket.create_connection = _bloqueado
    socket.getaddrinfo = _bloqueado
    socket.gethostbyname = _bloqueado
    socket.gethostbyname_ex = _bloqueado
    socket.socketpair = _bloqueado


def rede_bloqueada() -> bool:
    try:
        socket.create_connection(("1.1.1.1", 443), timeout=1)
    except OSError as e:
        return str(e) == _MENSAGEM
    return False
