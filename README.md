# FiscalGuard: Auditor de NCM/CEST e CFOP em Tempo Real (BLING)

Automatiza a auditoria preventiva de tributação cruzando o NCM/CEST do produto com a UF de destino e o regime tributário da empresa, bloqueando a emissão de NF-e com CFOP incorreto ou alíquota de ICMS desatualizada.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/bling/fiscalguard-auditor-de-ncm-cest-e-cfop-em-te
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/bling/fiscalguard-auditor-de-ncm-cest-e-cfop-em-te/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/bling/fiscalguard-auditor-de-ncm-cest-e-cfop-em-te`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/fiscalguard-auditor-de-ncm-cest-e-cfop-em-te/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
