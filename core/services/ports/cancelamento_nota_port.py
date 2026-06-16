from abc import ABC, abstractmethod
from typing import NamedTuple


class CancelamentoResult(NamedTuple):
    status: str
    protocolo_autorizacao: str


class CancelamentoNotaPort(ABC):
    @abstractmethod
    def cancelar(self, chave_acesso: str) -> CancelamentoResult:
        """
        Solicita o cancelamento de uma NF-e já autorizada.
        Retorna status e protocolo do cancelamento.
        """
        pass