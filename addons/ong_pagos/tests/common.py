def adjuntar_evidencia(pago, nombre="boleta.txt"):
    """Una evidencia mínima en el chatter: enviar la justificación exige al menos una."""
    return pago.env["ir.attachment"].create(
        {"name": nombre, "raw": b"Boleta ficticia de prueba", "res_model": pago._name, "res_id": pago.id}
    )


def justificar(pago, texto="Compra de cuadernos y lápices para 40 estudiantes."):
    """Ciclo completo de la justificación: la célula la envía y gestión central la aprueba."""
    pago.justificacion = texto
    adjuntar_evidencia(pago)
    pago.action_enviar_justificacion()
    pago.action_aprobar_justificacion()
