from sqlalchemy.exc import IntegrityError

from app.models.consignante import Consignante
from app.repositories.consignante_repository import ConsignanteRepository
from app.repositories.peca_repository import PecaRepository
from app.utils.errors import BusinessRuleError, NotFoundError, ValidationError

CAMPOS_TEXTO = {
    "nome": ("nome", 120, True),
    "cpf": ("CPF", 14, True),
    "telefone": ("telefone", 20, False),
    "email": ("e-mail", 120, False),
    "endereco": ("endereço", 255, False),
}


def _extrair_texto(
    payload: dict, campo: str, rotulo: str, limite: int, obrigatorio: bool
) -> str | None:
    valor = payload.get(campo)

    if valor is None:
        if obrigatorio:
            raise ValidationError(f"O campo '{rotulo}' é obrigatório.")
        return None

    if not isinstance(valor, str):
        raise ValidationError(f"O campo '{rotulo}' deve ser um texto.")

    valor = valor.strip()
    if obrigatorio and not valor:
        raise ValidationError(f"O campo '{rotulo}' é obrigatório.")
    if len(valor) > limite:
        raise ValidationError(
            f"O campo '{rotulo}' deve ter no máximo {limite} caracteres."
        )

    return valor or None


class ConsignanteService:
    """Regras de negócio de consignantes."""

    def __init__(
        self,
        repository: ConsignanteRepository | None = None,
        peca_repository: PecaRepository | None = None,
    ) -> None:
        self.repository = repository or ConsignanteRepository()
        self.peca_repository = peca_repository or PecaRepository()

    def listar(self, busca: str | None = None) -> list[Consignante]:
        termo = (busca or "").strip() or None
        return self.repository.list_all(termo)

    def obter(self, consignante_id: int) -> Consignante:
        consignante = self.repository.get_by_id(consignante_id)
        if consignante is None:
            raise NotFoundError("Consignante não encontrada.")
        return consignante

    def criar(self, payload: dict) -> Consignante:
        dados = {
            campo: _extrair_texto(payload, campo, rotulo, limite, obrigatorio)
            for campo, (rotulo, limite, obrigatorio) in CAMPOS_TEXTO.items()
        }

        if self.repository.cpf_em_uso(dados["cpf"]):
            raise BusinessRuleError("Já existe uma consignante com este CPF.")

        consignante = Consignante(**dados)
        try:
            return self.repository.create(consignante)
        except IntegrityError as exc:
            raise BusinessRuleError(
                "Não foi possível cadastrar: CPF já utilizado."
            ) from exc

    def atualizar(self, consignante_id: int, payload: dict) -> Consignante:
        consignante = self.obter(consignante_id)

        if not any(campo in payload for campo in CAMPOS_TEXTO):
            raise ValidationError("Nenhum campo válido foi informado para atualização.")

        dados = {}
        for campo, (rotulo, limite, obrigatorio) in CAMPOS_TEXTO.items():
            if campo not in payload:
                continue

            if campo == "cpf":
                novo_cpf = _extrair_texto(payload, campo, rotulo, limite, True)
                if self.repository.cpf_em_uso(novo_cpf, ignorar_id=consignante_id):
                    raise BusinessRuleError("Já existe uma consignante com este CPF.")
                dados[campo] = novo_cpf
            else:
                dados[campo] = _extrair_texto(
                    payload, campo, rotulo, limite, obrigatorio
                )

        for campo, valor in dados.items():
            setattr(consignante, campo, valor)

        try:
            return self.repository.save(consignante)
        except IntegrityError as exc:
            raise BusinessRuleError(
                "Não foi possível atualizar: CPF já utilizado."
            ) from exc

    def excluir(self, consignante_id: int) -> None:
        consignante = self.obter(consignante_id)

        total_pecas = self.peca_repository.count_by_consignante(consignante_id)
        if total_pecas > 0:
            raise BusinessRuleError(
                "Não é possível excluir uma consignante com peças cadastradas (RN-05). "
                "Remova ou transfira as peças antes."
            )

        try:
            self.repository.delete(consignante)
        except IntegrityError as exc:
            raise BusinessRuleError(
                "Não foi possível excluir a consignante por vínculos existentes."
            ) from exc
