# Database Schema (Market Backend)

## Overview

The database is multi-tenant and shared by many stores.
Each user and branch belongs to a specific store.

## Tables

### stores
- `id` INTEGER PK
- `name` VARCHAR(200) UNIQUE NOT NULL
- `ownerEmail` VARCHAR(255) UNIQUE NOT NULL
- `createdAt` DATETIME DEFAULT CURRENT_TIMESTAMP

Indexes and constraints:
- unique: `name`
- unique: `ownerEmail`

### branches
- `id` INTEGER PK
- `storeId` INTEGER FK -> `stores.id` ON DELETE CASCADE
- `name` VARCHAR(200) NOT NULL
- `addressEncrypted` VARCHAR(800) NOT NULL
- `createdAt` DATETIME DEFAULT CURRENT_TIMESTAMP

Indexes and constraints:
- unique (`storeId`, `name`)

### users
- `id` INTEGER PK
- `storeId` INTEGER FK -> `stores.id` ON DELETE CASCADE
- `branchId` INTEGER NULL FK -> `branches.id` ON DELETE SET NULL
- `fullNameEncrypted` VARCHAR(800) NOT NULL
- `username` VARCHAR(100) NOT NULL
- `email` VARCHAR(255) NOT NULL
- `passwordHash` VARCHAR(255) NOT NULL
- `role` VARCHAR(40) NOT NULL
- `isActive` BOOLEAN NOT NULL DEFAULT TRUE
- `createdAt` DATETIME DEFAULT CURRENT_TIMESTAMP

Indexes and constraints:
- unique (`storeId`, `username`)

### captchaChallenges
- `id` INTEGER PK
- `captchaId` VARCHAR(64) UNIQUE NOT NULL
- `answerHash` VARCHAR(255) NOT NULL
- `expiresAt` DATETIME NOT NULL
- `isUsed` BOOLEAN NOT NULL DEFAULT FALSE

### verificationCodes
- `id` INTEGER PK
- `email` VARCHAR(255) NOT NULL
- `purpose` VARCHAR(40) NOT NULL
- `codeHash` VARCHAR(255) NOT NULL
- `expiresAt` DATETIME NOT NULL
- `isUsed` BOOLEAN NOT NULL DEFAULT FALSE
- `createdAt` DATETIME DEFAULT CURRENT_TIMESTAMP

### categories
- `id` INTEGER PK
- `storeId` INTEGER FK -> `stores.id` ON DELETE CASCADE
- `name` VARCHAR(200) NOT NULL

Indexes and constraints:
- unique (`storeId`, `name`)

### products
- `id` INTEGER PK
- `storeId` INTEGER FK -> `stores.id` ON DELETE CASCADE
- `categoryId` INTEGER NULL FK -> `categories.id` ON DELETE SET NULL
- `name` VARCHAR(200) NOT NULL
- `barcode` VARCHAR(64) NOT NULL
- `quantity` INTEGER NOT NULL DEFAULT 0
- `price` NUMERIC(12, 2) NOT NULL

Indexes and constraints:
- unique (`storeId`, `barcode`)
- unique (`storeId`, `name`)

## Security model
- Passwords are stored as Argon2 hashes (`passwordHash`)
- Sensitive fields are encrypted with Fernet (`fullNameEncrypted`, `addressEncrypted`)
- Verification codes are stored hashed and never stored in plain text
- New code invalidates previous active code for the same (`email`, `purpose`)
- Used code is invalidated immediately
- Captcha is required before sending code

## Ownership model
- One `store` has many `branches`
- One `store` has many `users`
- One `store` has many `categories`
- One `category` has many `products`
- One `branch` has many `users`
- Owner account is a `users` row with role `owner`
