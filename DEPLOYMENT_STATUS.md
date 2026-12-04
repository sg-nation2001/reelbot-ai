# Deployment and automation status

## Container-ready
The API can be built with Docker and run locally using Docker Compose. The Compose port is bound to localhost only.

## Not safe to publish publicly yet
The API has no authentication or authorization. Do not deploy publicly until authenticated accounts, CSRF protections where relevant, rate limits, secret management, secure media storage, and audit logging are implemented.

## Cloud automation
A hosted scheduler cannot safely operate on a developer's local SQLite queue. Production cloud requires a managed database, persistent object storage, authentication, and an owner-configured schedule. Free-tier limits and sleep/egress policies vary.

## Publishing
The API only prepares and validates publication requests. It does not upload to YouTube, Instagram, or TikTok. Each platform needs official API eligibility, OAuth consent, account authorization, and a tested upload adapter. Configure credentials as protected secrets; never commit tokens or passwords.

## Android
The Expo companion starter is in mobile-control/. It is not yet a signed APK and currently provides read-only health/queue visibility.
