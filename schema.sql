CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    fam VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    otc VARCHAR(255) DEFAULT '',
    phone VARCHAR(50) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS coords (
    id SERIAL PRIMARY KEY,
    latitude NUMERIC(9, 6) NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude NUMERIC(9, 6) NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    height INTEGER NOT NULL CHECK (height BETWEEN -500 AND 10000)
);

CREATE TABLE IF NOT EXISTS pereval_added (
    id SERIAL PRIMARY KEY,
    beauty_title VARCHAR(255) DEFAULT '',
    title VARCHAR(255) NOT NULL,
    other_titles VARCHAR(255) DEFAULT '',
    connect TEXT DEFAULT '',
    add_time TIMESTAMP NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id),
    coords_id INTEGER NOT NULL REFERENCES coords(id),
    status VARCHAR(16) NOT NULL DEFAULT 'new'
        CHECK (status IN ('new', 'pending', 'accepted', 'rejected')),
    raw_data JSONB,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS pereval_levels (
    id SERIAL PRIMARY KEY,
    pereval_id INTEGER NOT NULL UNIQUE REFERENCES pereval_added(id) ON DELETE CASCADE,
    winter VARCHAR(10) DEFAULT '',
    summer VARCHAR(10) DEFAULT '',
    autumn VARCHAR(10) DEFAULT '',
    spring VARCHAR(10) DEFAULT ''
);

CREATE TABLE IF NOT EXISTS pereval_images (
    id SERIAL PRIMARY KEY,
    pereval_id INTEGER NOT NULL REFERENCES pereval_added(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    img BYTEA NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_pereval_status ON pereval_added(status);
CREATE INDEX IF NOT EXISTS idx_pereval_user_id ON pereval_added(user_id);
CREATE INDEX IF NOT EXISTS idx_pereval_coords_id ON pereval_added(coords_id);
CREATE INDEX IF NOT EXISTS idx_pereval_images_pereval_id ON pereval_images(pereval_id);
