from core.services.ports.cancelamento_nota_port import CancelamentoNotaPort, CancelamentoResult
from infrastructure.external_services.sefaz_client import SefazClient
from infrastructure.external_services.signer import Signer

class NotaFiscalCancelamentoAdapter(CancelamentoNotaPort):
    def __init__(self, sefaz_client: SefazClient, signer: Signer):
        self.sefaz_client = sefaz_client
        self.signer = signer

    def cancelar(self, chave_acesso: str) -> CancelamentoResult:
        xml = self.sefaz_client.generate_cancel_xml(chave_acesso)
        signed = self.signer.sign(xml)
        response = self.sefaz_client.send_cancel(signed)
        status = 'CANCELADA' if response.status == 'CANCELADO' else 'REJEITADA'
        return CancelamentoResult(status=status, protocolo_autorizacao=response.protocol_number)