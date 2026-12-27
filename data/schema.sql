CREATE TABLE departments (
    id     INTEGER PRIMARY KEY,
    name   TEXT NOT NULL UNIQUE,
    budget INTEGER NOT NULL
);

CREATE TABLE vendors (
    id     INTEGER PRIMARY KEY,
    name   TEXT NOT NULL UNIQUE,
    rating REAL NOT NULL
);

CREATE TABLE products (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL UNIQUE,
    price INTEGER NOT NULL
);

CREATE TABLE requests (
    id            INTEGER PRIMARY KEY,
    department_id INTEGER NOT NULL REFERENCES departments(id),
    product_id    INTEGER NOT NULL REFERENCES products(id),
    quantity      INTEGER NOT NULL,
    budget        INTEGER NOT NULL
);

CREATE TABLE quotes (
    id            INTEGER PRIMARY KEY,
    request_id    INTEGER NOT NULL REFERENCES requests(id),
    vendor_id     INTEGER NOT NULL REFERENCES vendors(id),
    total_price   INTEGER NOT NULL,
    delivery_days INTEGER NOT NULL
);

CREATE TABLE orders (
    id         INTEGER PRIMARY KEY,
    request_id INTEGER NOT NULL UNIQUE REFERENCES requests(id),
    quote_id   INTEGER NOT NULL UNIQUE REFERENCES quotes(id)
);

-- requests sent through the app; id is also the graph thread_id
CREATE TABLE cases (
    id         TEXT PRIMARY KEY,
    department TEXT NOT NULL REFERENCES departments(name),
    user_text  TEXT NOT NULL,
    status     TEXT NOT NULL DEFAULT 'processing'
               CHECK (status IN ('processing', 'needs_info', 'waiting', 'approved', 'rejected')),
    order_id   INTEGER UNIQUE REFERENCES orders(id),
    product    TEXT,
    budget     INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
