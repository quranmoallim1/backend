# Prisma access to the two PostgreSQL databases

The live site is a Python/Django backend. **Prisma does not serve Django
requests** — this folder is for optional Node.js/TypeScript scripts, reporting,
or a future Node service that needs typed access to the same two databases.

- `neon/schema.prisma` → `DATABASE_URL` (primary Neon DB: users, lessons,
  invoices, messages — all writes)
- `content/schema.prisma` → `SECONDARY_DATABASE_URL` (secondary DB: mirrored
  public content: `academy_course`, `academy_faq`, `academy_review`,
  `academy_sitesettings`, `academy_slot`, `academy_step`,
  `academy_newsitem`, `academy_page`, `academy_landingpage`)

## Setup on your machine

```bash
cd backend/prisma
npm install
export DATABASE_URL="postgresql://..."
export SECONDARY_DATABASE_URL="postgresql://..."
npm run pull:neon     # generate models from the Django-managed tables
npm run pull:content  # generate models from the mirrored tables
npm run generate      # generate both Prisma Clients
```

Generated clients live at `backend/prisma/generated/neon` and
`backend/prisma/generated/content`. Import them directly:

```js
import { PrismaClient as NeonClient } from "./generated/neon/client.js";
import { PrismaClient as ContentClient } from "./generated/content/client.js";
```

`prisma/` is excluded from the Vercel Python build via `.vercelignore`; the
deployed app only uses Django's database router.
