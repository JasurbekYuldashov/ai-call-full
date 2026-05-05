# AI Call — Admin Panel + Voice Agent Platform

Internal tool: vizual flow constructor + bot agentlar + kampaniyalar + jonli monitoring + webhooks.

## Stack

**Backend** (Python)
- FastAPI + SQLAlchemy 2.0 (async) + Alembic
- PostgreSQL 16 + Redis 7 + MinIO (S3-compatible audio storage)
- ARQ (Redis queue) — call orchestration + webhook delivery
- WebSocket — jonli call eventlari
- AI: Yandex SpeechKit TTS + Koyiljon STT + Gemini LLM + SIP/RTP

**Frontend** (TypeScript)
- Vite + React 18 + TypeScript
- shadcn/ui + Tailwind CSS
- TanStack Query + TanStack Router
- React Flow (xyflow) — vizual flow editor
- Zustand — state, React Hook Form + Zod — forms
- Recharts — analytics

**DevOps**
- Docker Compose (postgres, redis, minio, backend, web)
- Multi-stage Dockerfiles
- Makefile

## Tezkor boshlash

```bash
# 1) .env'ni sozlash
cp .env.example .env
# YANDEX_API_KEY, GEMINI_API_KEY, va boshqa ma'lumotlarni to'ldiring

# 2) Stack'ni ishga tushirish
make up

# 3) DB migratsiya + admin yaratish
make migrate
make seed

# 4) Brauzerda ochish
# Admin Panel: http://localhost:5173
# Backend API: http://localhost:8000/docs
# MinIO:       http://localhost:9001 (admin/admin12345)
```

## Strukturasi

```
ai-call-full/
├── backend/                  Python FastAPI
│   ├── app/
│   │   ├── core/             config, db, auth, deps
│   │   ├── models/           SQLAlchemy modellar
│   │   ├── schemas/          Pydantic
│   │   ├── api/v1/           REST routerlar
│   │   ├── services/         Biznes mantiq
│   │   ├── workers/          ARQ async tasks
│   │   ├── ws/               WebSocket
│   │   └── ai/               AI integratsiya (eski projektga bridge)
│   └── alembic/              Migratsiyalar
├── web/                      Vite + React + TS
│   └── src/
│       ├── pages/            Sahifalar (route'lar)
│       ├── components/       UI + layout
│       ├── features/         Feature-driven structure
│       ├── lib/              API client, utils
│       └── stores/           Zustand
├── docker/                   Container conffiglar
└── docker-compose.yml        Dev stack
```
