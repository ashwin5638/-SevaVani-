# Build stage
FROM node:20-alpine AS builder

WORKDIR /app

RUN apk add --no-cache python3 make g++

COPY package.json pnpm-lock.yaml* ./
RUN npm install -g pnpm@9 && pnpm install --frozen-lockfile

COPY . .
RUN pnpm run prebuild --platform android

# Production stage
FROM node:20-alpine

WORKDIR /app

COPY --from=builder /app /app

EXPOSE 8081

CMD ["npx", "expo", "start", "--host", "lan"]