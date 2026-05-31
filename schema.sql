DROP TABLE IF EXISTS Offers CASCADE;
DROP TABLE IF EXISTS Clothe CASCADE;

CREATE TABLE Offers(
    id SERIAL PRIMARY KEY NOT NULL,
    date TIMESTAMP NOT NULL,
    owner_id INT NOT NULL,
    addres VARCHAR(250) NOT NULL,
    statuss VARCHAR(50) NOT NULL,
        CHECK(statuss IN ('в опрацюванні', 'відправлено', 'прийнято'))
);

CREATE TABLE Clothe(
    wear_id SERIAL PRIMARY KEY NOT NULL,
    offer_id INT NOT NULL REFERENCES Offers(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL
);

CREATE TABLE Logs(
    id SERIAL PRIMARY KEY,
    action TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE OR REPLACE FUNCTION log_deleted_clothe()
RETURNS TRIGGER AS $$
BEGIN

    INSERT INTO Logs(action)
    VALUES (
        'Видалено товар ID ' || OLD.wear_id ||
        ' із замовлення ID ' || OLD.offer_id
    );

    RETURN OLD;

END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER after_clothe_delete
AFTER DELETE ON Clothe
FOR EACH ROW
EXECUTE FUNCTION log_deleted_clothe();