# Capítulo 1: Autenticación y Seguridad

## 1. Arquitectura de Identidad
eToro utiliza un flujo **OAuth2 con PKCE** (Proof Key for Code Exchange) para aplicaciones cliente y firmas **HMAC-SHA256** para llamadas de servidor a servidor (S2S). Todo pasa a través de Azure API Management.

## 2. Flujo OAuth2 (Grant Type: Authorization Code)
Para aplicaciones que actúan en nombre de un usuario:

1. **Autorización:** 
   - Endpoint: `GET https://login.etoro.com/oauth2/authorize`
   - Parámetros: `client_id`, `redirect_uri`, `response_type=code`, `scope=trade read_portfolio`, `code_challenge`.
2. **Intercambio:**
   - Endpoint: `POST https://api.etoro.com/oauth2/token`
   - Payload: `grant_type=authorization_code`, `code`, `client_id`, `client_secret`, `redirect_uri`, `code_verifier`.
3. **Respuesta:**
   ```json
   {
     "access_token": "eyJhb...",
     "refresh_token": "def50...",
     "expires_in": 3600,
     "token_type": "Bearer"
   }
   ```

## 3. Autenticación de Servidor (API Key + HMAC)
Para bots automatizados sin interfaz gráfica, cada petición debe ser firmada.

- **Header `Ocp-Apim-Subscription-Key`:** Tu llave primaria.
- **Header `X-eToro-Signature`:** Firma generada en tu backend.
  - *Fórmula:* `HMAC-SHA256(SecretKey, HTTP_Method + Request_Path + Timestamp + Payload_Hash)`
- **Header `X-eToro-Timestamp`:** Tiempo en formato ISO-8601 UTC. Las peticiones expiran a los 30 segundos.

## 4. Two-Factor Authentication (2FA)
Si el usuario requiere 2FA, el flujo OAuth2 fallará con un HTTP 401 y un payload especificando `"error": "interaction_required"`.
- Debes escuchar el canal de WebSockets o interceptar el callback para solicitar el código SMS/App y reenviar la petición con el header `X-eToro-2FA-Code`.
