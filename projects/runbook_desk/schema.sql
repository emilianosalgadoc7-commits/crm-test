CREATE TABLE articles(id INTEGER PRIMARY KEY, slug TEXT UNIQUE NOT NULL, version INTEGER NOT NULL CHECK(version>0), title TEXT NOT NULL, body TEXT NOT NULL);
CREATE VIRTUAL TABLE search_index USING fts5(title,body,content='articles',content_rowid='id',tokenize='unicode61');
CREATE TRIGGER article_added AFTER INSERT ON articles BEGIN
INSERT INTO search_index(rowid,title,body) VALUES(new.id,new.title,new.body);
END;
CREATE TRIGGER article_changed AFTER UPDATE ON articles BEGIN
INSERT INTO search_index(search_index,rowid,title,body) VALUES('delete',old.id,old.title,old.body);
INSERT INTO search_index(rowid,title,body) VALUES(new.id,new.title,new.body);
END;
CREATE TABLE bookmarks(owner TEXT,article INTEGER REFERENCES articles,PRIMARY KEY(owner,article)) WITHOUT ROWID;
