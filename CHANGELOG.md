## [9.35.1](https://github.com/mini-app-polis/common-python-utils/compare/v9.35.0...v9.35.1) (2026-12-28)

### Bug Fixes

* **deps:** bump the dependencies group with 7 updates ([6dcc614](https://github.com/mini-app-polis/common-python-utils/commit/6dcc61450f29f12d863ec92da263e1e65ff8f91e))
* **music:** stop expanding a venue name that is already the full name ([14a235d](https://github.com/mini-app-polis/common-python-utils/commit/14a235d36c6afebac4a04867bcec83470f80a202))

# [9.35.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.34.1...v9.35.0) (2026-12-24)

### Bug Fixes

* **review:** address the review's findings on [#316](https://github.com/mini-app-polis/common-python-utils/issues/316) ([1c9f782](https://github.com/mini-app-polis/common-python-utils/commit/1c9f7825244df8077c0fb66f6fd5044ffbf2c489))

### Features

* **contract:** report named secrets as compromised, and record one switched off ([952d7a7](https://github.com/mini-app-polis/common-python-utils/commit/952d7a72689bbad16c248a77165b0d2b1e9f8e03))

## [9.34.1](https://github.com/mini-app-polis/common-python-utils/compare/v9.34.0...v9.34.1) (2026-12-24)

### Bug Fixes

* **sentry:** never send local variables with an error ([63d986f](https://github.com/mini-app-polis/common-python-utils/commit/63d986f57b2a3ade58bad88a556e734ad6893ab9))

# [9.34.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.33.0...v9.34.0) (2026-12-23)

### Features

* **contract:** a filed task can be reported before it has an id ([974ea79](https://github.com/mini-app-polis/common-python-utils/commit/974ea79a39c7f1ec2d569e6a6972f74f6dd08893))

# [9.33.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.32.0...v9.33.0) (2026-12-23)

### Features

* **playlists:** add songs to Spotify in batches it accepts, read TIDAL artists and playlist descriptions ([db90ea4](https://github.com/mini-app-polis/common-python-utils/commit/db90ea4739d72ae3a213e45c4577e74eebb4b299))

# [9.32.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.31.2...v9.32.0) (2026-12-23)

### Features

* **contract:** codebase-review is a task source ([2f5cf5e](https://github.com/mini-app-polis/common-python-utils/commit/2f5cf5ef7884e243c9b6d1ae52d76d378dc40d10))

## [9.31.2](https://github.com/mini-app-polis/common-python-utils/compare/v9.31.1...v9.31.2) (2026-12-21)

### Bug Fixes

* **discord:** log a send the caller keeps as held for later, not dropping ([fa99990](https://github.com/mini-app-polis/common-python-utils/commit/fa9999009a89ec1620b1e588905e5d3cf3a98cfd))

## [9.31.1](https://github.com/mini-app-polis/common-python-utils/compare/v9.31.0...v9.31.1) (2026-12-21)

### Bug Fixes

* **spotify,tidal,swingstation:** cap a retry wait at 10s so one service's limit fails fast ([5b6cd5a](https://github.com/mini-app-polis/common-python-utils/commit/5b6cd5a686ed25a98d0b4394a2063788fae32504))
* **tidal,swingstation:** fail fast on a retry wait longer than 60s instead of sleeping the run ([b300d48](https://github.com/mini-app-polis/common-python-utils/commit/b300d48284dc2189d40cb05e47d80f8824661335))

# [9.31.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.30.0...v9.31.0) (2026-12-21)

### Features

* **spotify:** raise SpotifyRateLimited instead of sleeping on a long Retry-After ([660f017](https://github.com/mini-app-polis/common-python-utils/commit/660f01756875d5433201ffdb9670e76dbd17e30d))

# [9.30.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.29.0...v9.30.0) (2026-12-21)


### Features

* **contract:** sets carry where they were played: location, city, region, country, time zone and event type ([1feae32](https://github.com/mini-app-polis/common-python-utils/commit/1feae32e23c46e031cc126f24bc5808a5a901789))

# [9.29.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.28.0...v9.29.0) (2026-12-20)


### Features

* **venues:** resolve venue and event names through the API's alias list ([797cbad](https://github.com/mini-app-polis/common-python-utils/commit/797cbadda7b068ccad38e339759fa1704500f4a9))

# [9.28.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.27.1...v9.28.0) (2026-12-20)


### Features

* **places:** return the place's time zone with its address ([a6fff9c](https://github.com/mini-app-polis/common-python-utils/commit/a6fff9c72979b8d6d4f600d918a72d43df8e0aaa))

## [9.27.1](https://github.com/mini-app-polis/common-python-utils/compare/v9.27.0...v9.27.1) (2026-12-20)


### Bug Fixes

* **deps:** bump the minor-and-patch group with 6 updates ([1bd433e](https://github.com/mini-app-polis/common-python-utils/commit/1bd433e1515f3b3966cd44c279f59293c662c0d1))

# [9.27.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.26.0...v9.27.0) (2026-12-18)


### Features

* **tidal:** pace TIDAL requests at least 0.5s apart to stay under the rate limit ([3874a22](https://github.com/mini-app-polis/common-python-utils/commit/3874a22bb05080b67e9c39b6d0f7d559daecf967))

# [9.26.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.25.1...v9.26.0) (2026-12-17)


### Features

* **google:** look up a named place's city and country with the Places API ([e9d9677](https://github.com/mini-app-polis/common-python-utils/commit/e9d9677ab7364871951f929afc6ac9b2a64aefe1))

## [9.25.1](https://github.com/mini-app-polis/common-python-utils/compare/v9.25.0...v9.25.1) (2026-12-17)


### Bug Fixes

* **tidal:** search with filter[query] on /searchResults, as TIDAL now requires ([37f069c](https://github.com/mini-app-polis/common-python-utils/commit/37f069c92f58301b92e5b55a94f3467ecbb6d019))

# [9.25.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.24.0...v9.25.0) (2026-12-16)


### Features

* **api:** release a transcription file's dispatch claim ([456f697](https://github.com/mini-app-polis/common-python-utils/commit/456f6972b79f26993a533b98a83775437a77e567))

# [9.24.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.23.0...v9.24.0) (2026-12-16)


### Bug Fixes

* **swingstation:** log a fixed message when the API key is unset ([0c1f41e](https://github.com/mini-app-polis/common-python-utils/commit/0c1f41eddce6a6b7b0a4f53361bdc620bba29a01))


### Features

* add a SwingStation client, Spotify playlist descriptions and the SwingStation stats contract ([2ecd9a1](https://github.com/mini-app-polis/common-python-utils/commit/2ecd9a1428fadf0b0b560ebe73d42e8364e46130))
* **api:** record a secret's first value as an issued event, not a rotation ([192f0c1](https://github.com/mini-app-polis/common-python-utils/commit/192f0c13ce4d799fa4cef531d5484639404de261))

# [9.23.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.22.0...v9.23.0) (2026-12-16)


### Bug Fixes

* **contract:** pass path parameters through the recording client, and skip set publishing until the dev API serves it ([f5dbe17](https://github.com/mini-app-polis/common-python-utils/commit/f5dbe1772aa3523777a95ad34f7f439db586e93e))


### Features

* **api:** record where a set is published (Spotify playlist, start time, SwingStation) ([4cf7f04](https://github.com/mini-app-polis/common-python-utils/commit/4cf7f04ba0bf70d79f5ec174053f6138549441a4))

# [9.22.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.21.0...v9.22.0) (2026-12-16)


### Features

* **tidal:** trim a playlist to its newest tracks ([45613fe](https://github.com/mini-app-polis/common-python-utils/commit/45613fec7627257fa48d3d868aaef0557c5d0767))

# [9.21.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.20.0...v9.21.0) (2026-12-16)


### Features

* **api:** add the TIDAL playlist ingest contract and client method ([2ac672a](https://github.com/mini-app-polis/common-python-utils/commit/2ac672ab580d112d5ed32a53ef20f025d989a18b))
* **tidal:** list the owner's playlists with snapshot fields, and read the owner's user id ([cdd85c0](https://github.com/mini-app-polis/common-python-utils/commit/cdd85c0da6b636507841e9c54c3f12562448f1ef))

# [9.20.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.19.0...v9.20.0) (2026-12-15)


### Features

* **tidal:** a TIDAL client on TIDAL's official API v2: track search, and playlist create, find, add, read and clear with the owner's token ([80cec14](https://github.com/mini-app-polis/common-python-utils/commit/80cec1465f050f0c14cacd60d4fe44e5b7384097))

# [9.19.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.18.2...v9.19.0) (2026-12-14)


### Features

* **cog-reports:** share deadline check, run-report conveniences and catalog lookup key ([5ca0f96](https://github.com/mini-app-polis/common-python-utils/commit/5ca0f960d40b9673fc4b60d4b4da4058fd8b49ca))

## [9.18.2](https://github.com/mini-app-polis/common-python-utils/compare/v9.18.1...v9.18.2) (2026-12-14)


### Bug Fixes

* **contract:** read a child of a child task id (PREFIX-N-YY-YY) as one id ([6f1a556](https://github.com/mini-app-polis/common-python-utils/commit/6f1a5560c69b3b785ff8df573145644b3faae5a1))

## [9.18.1](https://github.com/mini-app-polis/common-python-utils/compare/v9.18.0...v9.18.1) (2026-12-14)


### Bug Fixes

* **deps:** bump the minor-and-patch group with 7 updates ([8ad82bf](https://github.com/mini-app-polis/common-python-utils/commit/8ad82bf7ee6df756a51ee5524a063d02d5145798))

# [9.18.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.17.5...v9.18.0) (2026-12-12)


### Features

* **contract:** category task ids, discord source, parent_id and the task-request record ([e22e88c](https://github.com/mini-app-polis/common-python-utils/commit/e22e88c749bfa4ca5e316eee6bc29b18752b5cd2))
* **google:** read-only calendar client in its own extra ([23c0b46](https://github.com/mini-app-polis/common-python-utils/commit/23c0b46a0b3906c1f0f0c6dddcb10a3295276983))

## [9.17.5](https://github.com/mini-app-polis/common-python-utils/compare/v9.17.4...v9.17.5) (2026-12-12)


### Bug Fixes

* **spotify:** link the default playlist description to the wcs set history ([8d5cf5a](https://github.com/mini-app-polis/common-python-utils/commit/8d5cf5a7b2d6760583648c2340962910d9fff79b))

## [9.17.4](https://github.com/mini-app-polis/common-python-utils/compare/v9.17.3...v9.17.4) (2026-12-11)


### Bug Fixes

* **release:** publish through the production trusted publisher ([60d6120](https://github.com/mini-app-polis/common-python-utils/commit/60d61205d318d5666bb3f2bf0f2c2625316f15bb))

## [9.17.3](https://github.com/mini-app-polis/common-python-utils/compare/v9.17.2...v9.17.3) (2026-12-09)


### Bug Fixes

* **google:** escape backslashes in every Drive search, not only quotes ([684f498](https://github.com/mini-app-polis/common-python-utils/commit/684f498a629884fde9c63e922cfcf964d7cd77c7))

## [9.17.2](https://github.com/mini-app-polis/common-python-utils/compare/v9.17.1...v9.17.2) (2026-12-09)


### Bug Fixes

* **contract:** wait for a waking development API before the suite runs ([c541073](https://github.com/mini-app-polis/common-python-utils/commit/c5410732b13ac3d0c50092924af9fe0a6cdfea4d))

## [9.17.1](https://github.com/mini-app-polis/common-python-utils/compare/v9.17.0...v9.17.1) (2026-12-09)


### Bug Fixes

* **api:** retry GETs on Cloudflare 520-524 origin errors ([545eb14](https://github.com/mini-app-polis/common-python-utils/commit/545eb14610f77b638b61997801d851775313d039))

# [9.17.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.16.1...v9.17.0) (2026-12-08)


### Features

* **music:** read unlabelled song lines as title, then artist ([aedb98f](https://github.com/mini-app-polis/common-python-utils/commit/aedb98f8aa3d9a3001ba9ffaeed9677b8bdcb5f9))

## [9.16.1](https://github.com/mini-app-polis/common-python-utils/compare/v9.16.0...v9.16.1) (2026-12-07)


### Bug Fixes

* **deps:** bump the minor-and-patch group with 4 updates ([996718d](https://github.com/mini-app-polis/common-python-utils/commit/996718dab8497d2b04b983867a24e1795f564c22))
* **deps:** patch vulnerable dependencies (filelock) ([6a29220](https://github.com/mini-app-polis/common-python-utils/commit/6a29220a8e66434a0f9e360090248bf164523de1))

# [9.16.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.15.1...v9.16.0) (2026-12-04)


### Features

* **music:** read file URLs as song paths, as in djay Pro set exports ([8aee939](https://github.com/mini-app-polis/common-python-utils/commit/8aee939723cd5c57fc311399a83d499d057bf5b2))

## [9.15.1](https://github.com/mini-app-polis/common-python-utils/compare/v9.15.0...v9.15.1) (2026-12-04)


### Bug Fixes

* **music:** validate playlist records with Pydantic models ([dae8e7a](https://github.com/mini-app-polis/common-python-utils/commit/dae8e7a8f6b5748bd0e259e51527042b281ecad0)), closes [#259](https://github.com/mini-app-polis/common-python-utils/issues/259)

# [9.15.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.14.5...v9.15.0) (2026-12-04)


### Features

* **music:** parse DJ song lists and grade title/artist matches ([0ed5977](https://github.com/mini-app-polis/common-python-utils/commit/0ed5977b882fe41654d30755050dad2e61669299))

## [9.14.5](https://github.com/mini-app-polis/common-python-utils/compare/v9.14.4...v9.14.5) (2026-12-03)


### Bug Fixes

* **google:** log a deadline-cut retry as a warning, not an error ([22de00f](https://github.com/mini-app-polis/common-python-utils/commit/22de00f93d56f259b1a26f1dc43ba41edc0bcee3))

## [9.14.4](https://github.com/mini-app-polis/common-python-utils/compare/v9.14.3...v9.14.4) (2026-12-01)


### Bug Fixes

* **deps:** bump the minor-and-patch group with 9 updates ([3f8c848](https://github.com/mini-app-polis/common-python-utils/commit/3f8c848007f9190e2518806597beeddde58a21f7))

## [9.14.3](https://github.com/mini-app-polis/common-python-utils/compare/v9.14.2...v9.14.3) (2026-11-23)


### Bug Fixes

* **deps:** bump the minor-and-patch group with 7 updates ([00119a8](https://github.com/mini-app-polis/common-python-utils/commit/00119a88bc838ab3f7565c873231fc48400fffaf))

## [9.14.2](https://github.com/mini-app-polis/common-python-utils/compare/v9.14.1...v9.14.2) (2026-11-17)


### Bug Fixes

* **google:** retry a TLS session OpenSSL 3 reports as an unexpected EOF ([a96267e](https://github.com/mini-app-polis/common-python-utils/commit/a96267e3ca9105e35ca3b0732979a0389fabbc6b))

## [9.14.1](https://github.com/mini-app-polis/common-python-utils/compare/v9.14.0...v9.14.1) (2026-11-17)


### Bug Fixes

* **activity:** fall back to the activity channel when change_channel returns only whitespace ([c66f22f](https://github.com/mini-app-polis/common-python-utils/commit/c66f22fb79448ef2aeb655804c194350f8325944))

# [9.14.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.13.2...v9.14.0) (2026-11-17)


### Features

* **activity:** let a service route a caller's change summaries to their own channel ([64cb0c3](https://github.com/mini-app-polis/common-python-utils/commit/64cb0c3ab31cd6229f31638e43f01681f4ba6c48))

## [9.13.2](https://github.com/mini-app-polis/common-python-utils/compare/v9.13.1...v9.13.2) (2026-11-16)


### Bug Fixes

* **google:** retry Drive media download chunks ([cdc1000](https://github.com/mini-app-polis/common-python-utils/commit/cdc10004f8fdb61de0d943330bb9f1af61ed36c6))

## [9.13.1](https://github.com/mini-app-polis/common-python-utils/compare/v9.13.0...v9.13.1) (2026-11-15)


### Bug Fixes

* **deps:** bump the minor-and-patch group with 8 updates ([11da876](https://github.com/mini-app-polis/common-python-utils/commit/11da876bce05e5d27f99f2d3c02ebfd049a7de9a))

# [9.13.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.12.0...v9.13.0) (2026-11-15)


### Features

* **api:** carry agent Done when answers and per-file reconcile kind approvals in the contract ([2b43030](https://github.com/mini-app-polis/common-python-utils/commit/2b430300e244351d0a4a4ee65a103ed1d76a8c56))

# [9.12.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.11.0...v9.12.0) (2026-11-15)


### Features

* **mp3:** add the FX role comment rule to the fx profile ([b3d676f](https://github.com/mini-app-polis/common-python-utils/commit/b3d676f3855294aed4c83f3c17729803d1c956c2))

# [9.11.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.10.4...v9.11.0) (2026-11-14)


### Features

* **api:** list each library file's fields with an open reconcile difference ([8f01051](https://github.com/mini-app-polis/common-python-utils/commit/8f01051e13b3cefceb2bac38de4536a1babc81c3))

## [9.10.4](https://github.com/mini-app-polis/common-python-utils/compare/v9.10.3...v9.10.4) (2026-11-13)


### Bug Fixes

* **contract:** read the API's commit from /version and say what started the run ([dbcbad6](https://github.com/mini-app-polis/common-python-utils/commit/dbcbad693b4a442e875dd25f7e3a483ecc838c52))
* **pipeline-status:** keep a section's heading with its rows when a run report is split ([35adb15](https://github.com/mini-app-polis/common-python-utils/commit/35adb15dd3b3dd26709e3f150b55d81d017397aa))

## [9.10.3](https://github.com/mini-app-polis/common-python-utils/compare/v9.10.2...v9.10.3) (2026-11-13)


### Bug Fixes

* **api:** retry any POST that Cloudflare's edge rate limit blocked with an HTML 429 ([6d0b122](https://github.com/mini-app-polis/common-python-utils/commit/6d0b12293c9d9adca19b015c3d6626469d0534fe))

## [9.10.2](https://github.com/mini-app-polis/common-python-utils/compare/v9.10.1...v9.10.2) (2026-11-13)


### Bug Fixes

* **deps:** patch vulnerable dependencies (opentelemetry-api) ([148864d](https://github.com/mini-app-polis/common-python-utils/commit/148864d822805f24be6dc8a19ee835c9de94212b))
* **pipeline_status:** label every part of a split run report and repeat the counts on each ([50a665f](https://github.com/mini-app-polis/common-python-utils/commit/50a665ff4ba30abd8c84deaf38cf1e06a1b4d9c2))

## [9.10.1](https://github.com/mini-app-polis/common-python-utils/compare/v9.10.0...v9.10.1) (2026-11-12)


### Bug Fixes

* **api:** retry a POST that Cloudflare's edge rate limit answered with 429 ([9b00e8a](https://github.com/mini-app-polis/common-python-utils/commit/9b00e8a533ed80c4efcff9e442e6c2c1c5af0da2))

# [9.10.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.9.1...v9.10.0) (2026-11-12)


### Features

* **api:** retry POST /v1/catalog/library/files on 429 with GET's backoff ([fa677fd](https://github.com/mini-app-polis/common-python-utils/commit/fa677fd10450673eeaa2e0271cd4489dc968a3c4))

## [9.9.1](https://github.com/mini-app-polis/common-python-utils/compare/v9.9.0...v9.9.1) (2026-11-12)


### Bug Fixes

* **mp3:** stop reading the date key music_tag never has ([21c6fc5](https://github.com/mini-app-polis/common-python-utils/commit/21c6fc56fb4177a9789f883c7623cb12b4773da9))

# [9.9.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.8.0...v9.9.0) (2026-11-12)


### Features

* **mp3:** rule profiles (main, fx) applied through AudioTagger, and BPM and label in every format ([9b0dfb6](https://github.com/mini-app-polis/common-python-utils/commit/9b0dfb6ccbfc86490d16a4f061075d9968ede4d2))

# [9.8.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.7.0...v9.8.0) (2026-11-11)


### Features

* **mp3:** tag FLAC, Ogg, M4A, WAV and AIFF files with AudioTagger ([da84e3d](https://github.com/mini-app-polis/common-python-utils/commit/da84e3d650c558117d47a8b80aff4bccf62cb672))

# [9.7.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.6.0...v9.7.0) (2026-11-11)


### Features

* **contract:** carry an entry's library and raise OtherLibraryError for a cross-library link ([fbbc8e9](https://github.com/mini-app-polis/common-python-utils/commit/fbbc8e92d651152d740ba7dee1165c3c1298c613))
* **contract:** queue messages carry the request that asked for them ([d12b0ef](https://github.com/mini-app-polis/common-python-utils/commit/d12b0efb90cac35dad35a9dda23a940ac59f2dc7))

# [9.6.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.5.0...v9.6.0) (2026-11-11)


### Features

* **contract:** mark owner-edit entries in catalog matches and displays ([3586fbd](https://github.com/mini-app-polis/common-python-utils/commit/3586fbdd0f47324328804b46072f91f93e3fe3ae))

# [9.5.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.4.0...v9.5.0) (2026-11-10)


### Features

* **api:** approve reconcile differences for the file, sending its value up to the catalog ([7ace36c](https://github.com/mini-app-polis/common-python-utils/commit/7ace36c6622e2f6a10bae35bddf75b4e3046867c))

# [9.4.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.3.0...v9.4.0) (2026-11-10)


### Features

* **api:** read feature flags through KaianoApiClient.list_flags ([5ec71c9](https://github.com/mini-app-polis/common-python-utils/commit/5ec71c98cbcb0220c238c6cf2ccdaf322b919af7))

# [9.3.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.2.0...v9.3.0) (2026-11-09)


### Features

* **contract:** report a library file's tags edited outside the pipeline, and let a rollback forget its synced values ([b4810bc](https://github.com/mini-app-polis/common-python-utils/commit/b4810bc9e675461758aab759e067ac9f81db2ecf))

# [9.2.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.1.0...v9.2.0) (2026-11-09)


### Features

* **contract:** record the owned fields a library file was last synced with ([d26e11e](https://github.com/mini-app-polis/common-python-utils/commit/d26e11ec479bf9b6395bc8a7ea1f49d390c8de60))

# [9.1.0](https://github.com/mini-app-polis/common-python-utils/compare/v9.0.2...v9.1.0) (2026-11-09)


### Features

* **api:** list_library_files pages after a row's id ([34f8e09](https://github.com/mini-app-polis/common-python-utils/commit/34f8e0935bf5447d93871d9ea94ce5705aab09e4))

## [9.0.2](https://github.com/mini-app-polis/common-python-utils/compare/v9.0.1...v9.0.2) (2026-11-09)


### Bug Fixes

* **pipeline-status:** a run that reaches its deadline is a planned stop, not a crash ([a5d3357](https://github.com/mini-app-polis/common-python-utils/commit/a5d33577b26391eba661793999353631fdffade0))

## [9.0.1](https://github.com/mini-app-polis/common-python-utils/compare/v9.0.0...v9.0.1) (2026-11-08)


### Bug Fixes

* **deps:** bump the minor-and-patch group with 5 updates ([e939b6a](https://github.com/mini-app-polis/common-python-utils/commit/e939b6a7e0fdb2f26365722cdb85af011c1818ec))
* **deps:** bump types-requests from 2.33.0.20261006 to 2.33.0.20261030 ([3b229f0](https://github.com/mini-app-polis/common-python-utils/commit/3b229f0a5f7714deddf2f90638c1400abfb21611))

# [9.0.0](https://github.com/mini-app-polis/common-python-utils/compare/v8.10.1...v9.0.0) (2026-11-08)


* feat!: require Python 3.14 ([3cf056d](https://github.com/mini-app-polis/common-python-utils/commit/3cf056d79ac827e896dfc27afcad696fb988f726))


### BREAKING CHANGES

* requires-python is now >=3.14; consumers on Python 3.11 can no longer install this package.

## [8.10.1](https://github.com/mini-app-polis/common-python-utils/compare/v8.10.0...v8.10.1) (2026-11-08)


### Bug Fixes

* **google:** a failed call no longer keeps its callers' frames, and their file bytes, alive ([378e174](https://github.com/mini-app-polis/common-python-utils/commit/378e174a4c5a26265bf7eec1ceb75c19bc971e12))

# [8.10.0](https://github.com/mini-app-polis/common-python-utils/compare/v8.9.0...v8.10.0) (2026-11-07)


### Features

* **library:** a library entry can be previewed: the entry the call would make, nothing saved ([9bfef54](https://github.com/mini-app-polis/common-python-utils/commit/9bfef5483044e333652d2af1fc0a7fe7e2e0d1ee))

# [8.9.0](https://github.com/mini-app-polis/common-python-utils/compare/v8.8.0...v8.9.0) (2026-11-07)


### Features

* **contract:** library reconcile differences and approvals endpoints ([f83d29e](https://github.com/mini-app-polis/common-python-utils/commit/f83d29ebd9b9876dab5204f5387167f99151662b))

# [8.8.0](https://github.com/mini-app-polis/common-python-utils/compare/v8.7.0...v8.8.0) (2026-11-07)


### Features

* **contract:** deejay runs accept the library-reconcile mode ([d8fcc35](https://github.com/mini-app-polis/common-python-utils/commit/d8fcc3526c1f51ad5bb2338550bf340bcc19f4df))

# [8.7.0](https://github.com/mini-app-polis/common-python-utils/compare/v8.6.1...v8.7.0) (2026-11-07)


### Features

* **facts:** generate --stage adds facts.json to the commit being made when it changed ([3c2e22c](https://github.com/mini-app-polis/common-python-utils/commit/3c2e22cd3deea8ebb25c800f4234e5c1aa5816bd))

## [8.6.1](https://github.com/mini-app-polis/common-python-utils/compare/v8.6.0...v8.6.1) (2026-11-07)


### Performance Improvements

* **drive:** update a small file in one request ([3f5df8b](https://github.com/mini-app-polis/common-python-utils/commit/3f5df8b35bc66183869091660e63a1ae8323af87))

# [8.6.0](https://github.com/mini-app-polis/common-python-utils/compare/v8.5.0...v8.6.0) (2026-11-07)


### Features

* **api:** a library file's own tags and why it could not be identified ([ed78e50](https://github.com/mini-app-polis/common-python-utils/commit/ed78e50bc25f3a6436e6e0dc2232e9c034d38987))

# [8.5.0](https://github.com/mini-app-polis/common-python-utils/compare/v8.4.0...v8.5.0) (2026-11-07)


### Features

* **api:** the duplicate report contract, and listing library files by trash request ([43d5211](https://github.com/mini-app-polis/common-python-utils/commit/43d52111e0d12cb79db553f54dfbb6c48f3122f7))

# [8.4.0](https://github.com/mini-app-polis/common-python-utils/compare/v8.3.0...v8.4.0) (2026-11-07)


### Features

* **api:** the library sync contract and client methods ([afbca4d](https://github.com/mini-app-polis/common-python-utils/commit/afbca4d6bade75490802e98c8ebf878ce7a03bb9))

# [8.3.0](https://github.com/mini-app-polis/common-python-utils/compare/v8.2.0...v8.3.0) (2026-11-06)


### Features

* **api:** the catalog display read and fill-up contract and client methods ([56720d8](https://github.com/mini-app-polis/common-python-utils/commit/56720d80a96d2ea850027fc8a0959b52564b4cc8))

# [8.2.0](https://github.com/mini-app-polis/common-python-utils/compare/v8.1.0...v8.2.0) (2026-11-06)


### Features

* **api:** the library registry contract and client methods ([002e5a4](https://github.com/mini-app-polis/common-python-utils/commit/002e5a4974cd1d9559f7856629abe48c6c11e7eb))

# [8.1.0](https://github.com/mini-app-polis/common-python-utils/compare/v8.0.1...v8.1.0) (2026-11-06)


### Features

* **facts:** ship a pre-commit hook that regenerates facts.json ([b0d2a4f](https://github.com/mini-app-polis/common-python-utils/commit/b0d2a4f7e966fd42df693caee31cc9598a4ac517))

## [8.0.1](https://github.com/mini-app-polis/common-python-utils/compare/v8.0.0...v8.0.1) (2026-11-05)


### Bug Fixes

* **packaging:** restore the facts, file-task, request-sweep and check-doppler-keys commands ([38afe61](https://github.com/mini-app-polis/common-python-utils/commit/38afe61ed5f5170e237aa08aa0a74e0e2baba2fc))

# [8.0.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.20.0...v8.0.0) (2026-11-05)


* feat!: move the Google, Spotify and MP3 dependencies into extras ([d280548](https://github.com/mini-app-polis/common-python-utils/commit/d28054844af8640537b6cb3a1f5935cbdf0b6c4f))


### BREAKING CHANGES

* the base install no longer brings google-auth, google-api-python-client, gspread, spotipy, mutagen, music-tag, pyacoustid, musicbrainzngs or jsonschema. Add the google, spotify, mp3 or llm extra for the modules you import.

# [7.20.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.19.0...v7.20.0) (2026-11-05)


### Bug Fixes

* **deps:** patch vulnerable dependencies (oauthlib) ([692c7ce](https://github.com/mini-app-polis/common-python-utils/commit/692c7ce2cebf6ab5009c5d72dcc0b300e03dc1e7))


### Features

* **pipeline-status:** name every item with list_all and split long reports across messages ([c0ebc17](https://github.com/mini-app-polis/common-python-utils/commit/c0ebc17a51feb58e9965bae60f70c691d632072e))

# [7.19.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.18.1...v7.19.0) (2026-11-05)


### Features

* **contract:** record the evaluated application's version and commit on a finding ([6266475](https://github.com/mini-app-polis/common-python-utils/commit/6266475142e0b6b847fc084bc15cf8e117c5fa45))

## [7.18.1](https://github.com/mini-app-polis/common-python-utils/compare/v7.18.0...v7.18.1) (2026-11-05)


### Bug Fixes

* **contract:** probe the refining endpoints now that the dev API serves them ([759cfe8](https://github.com/mini-app-polis/common-python-utils/commit/759cfe831235ff5e31625204c200a674b91ee7be))

# [7.18.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.17.0...v7.18.0) (2026-11-05)


### Bug Fixes

* **contract:** hold the refining endpoints out of the suite until the dev API serves them ([18b00cb](https://github.com/mini-app-polis/common-python-utils/commit/18b00cb0b96b7885655f1a1a8eeed37c3905d0a2))


### Features

* **api:** add the refining contract beside the grooming names ([b4ab1f9](https://github.com/mini-app-polis/common-python-utils/commit/b4ab1f9b1181a40077c61fc724631218a4d48ac0))

# [7.17.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.16.0...v7.17.0) (2026-11-05)


### Features

* **api:** rename grooming to refining in the task-board contract ([c92507f](https://github.com/mini-app-polis/common-python-utils/commit/c92507f8d1997677aa8e903e30c0d72522a993c3))

# [7.16.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.15.0...v7.16.0) (2026-11-04)


### Features

* **facts:** accept a list of globs and recurse on ** ([ecf2f98](https://github.com/mini-app-polis/common-python-utils/commit/ecf2f98fab086eaf8d09a0a997a5ee8a2028ebe7))

# [7.15.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.14.0...v7.15.0) (2026-11-04)


### Features

* **asana:** add reopen_task to mark a task incomplete ([3d70749](https://github.com/mini-app-polis/common-python-utils/commit/3d7074975a6fb00e0b857fdef84ad6dd817f0b66))

# [7.14.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.13.0...v7.14.0) (2026-11-04)


### Features

* remove the detected-problem task sources from the contract ([2ad74a8](https://github.com/mini-app-polis/common-python-utils/commit/2ad74a8af198e8585247932af8b19311d5b46208))

# [7.13.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.12.0...v7.13.0) (2026-11-04)


### Features

* **facts:** count matches across files, within regions, and distinct ([6c1ee95](https://github.com/mini-app-polis/common-python-utils/commit/6c1ee95a962ff20b3d267c41071068636e708d51))

# [7.12.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.11.0...v7.12.0) (2026-11-04)


### Features

* add facts command to publish the figures a repo owns ([3e07c36](https://github.com/mini-app-polis/common-python-utils/commit/3e07c36c7c379b16842dfdbbb21e3b0c1390c7d8))

# [7.11.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.10.0...v7.11.0) (2026-11-03)


### Features

* **contract:** deejay-cog runs accept the library-backfill mode ([ef43360](https://github.com/mini-app-polis/common-python-utils/commit/ef4336050ed1b5e91c012b8b00e435566fc9f5f9))

# [7.10.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.9.1...v7.10.0) (2026-11-03)


### Features

* **contract:** deejay-cog runs accept the new-music mode ([20885db](https://github.com/mini-app-polis/common-python-utils/commit/20885db39f27b6e46df8bf595ca292322c1a39d3))

## [7.9.1](https://github.com/mini-app-polis/common-python-utils/compare/v7.9.0...v7.9.1) (2026-11-02)


### Bug Fixes

* **google:** stop reporting a recipient Drive refuses as an error ([1eea558](https://github.com/mini-app-polis/common-python-utils/commit/1eea55867ce4b121ac2201d906a9b4e3ad7a4668))

# [7.9.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.8.3...v7.9.0) (2026-11-02)


### Features

* **api:** add the infra-apply task source to the task contract ([cc3d5ab](https://github.com/mini-app-polis/common-python-utils/commit/cc3d5ab51b1abef9db8f80eb2ac3fea31c3bea31))

## [7.8.3](https://github.com/mini-app-polis/common-python-utils/compare/v7.8.2...v7.8.3) (2026-11-02)


### Bug Fixes

* **google:** refuse a folder id that is not a Drive id before querying Drive ([e5dcbdb](https://github.com/mini-app-polis/common-python-utils/commit/e5dcbdb7bd937e499e80ff001a6d2bcaf2b2c8dc))

## [7.8.2](https://github.com/mini-app-polis/common-python-utils/compare/v7.8.1...v7.8.2) (2026-11-01)


### Bug Fixes

* **deps:** bump anthropic from 1.15.0 to 2.3.0 in the majors group ([5e10d64](https://github.com/mini-app-polis/common-python-utils/commit/5e10d643f448c1fae4fc12499b0b2d66218a2181))
* **deps:** bump the minor-and-patch group with 4 updates ([abadc18](https://github.com/mini-app-polis/common-python-utils/commit/abadc18cb715001df24aec71cd9d3be08f603519))

## [7.8.1](https://github.com/mini-app-polis/common-python-utils/compare/v7.8.0...v7.8.1) (2026-11-01)


### Bug Fixes

* **testing:** skip the route ledger check when no test ran ([c161157](https://github.com/mini-app-polis/common-python-utils/commit/c16115702a15d98231b5cb6b1acc3debf5753fcc))

# [7.8.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.7.0...v7.8.0) (2026-10-31)


### Features

* **testing:** add the shared route-ledger pytest plugin (TEST-018) ([826d0f8](https://github.com/mini-app-polis/common-python-utils/commit/826d0f802b91121227e6d4da4351443c6cd27c44))

# [7.7.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.6.0...v7.7.0) (2026-10-31)


### Bug Fixes

* **deps:** patch vulnerable dependencies (pyasn1) ([3255452](https://github.com/mini-app-polis/common-python-utils/commit/32554521b3ade6312dadea704d1a0ed2f3779976))


### Features

* **environment:** add log_settings to log effective settings with values only for allowlisted names ([8898ccb](https://github.com/mini-app-polis/common-python-utils/commit/8898ccbf66d69b047a647fd805afb0cb5ac9d3cb))

# [7.6.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.5.0...v7.6.0) (2026-10-30)


### Features

* **tasks:** request a sweep on demand with groom and agents flags ([18c2160](https://github.com/mini-app-polis/common-python-utils/commit/18c21602e257f3ac915dab187ff8efcc8bf7f338))

# [7.5.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.4.0...v7.5.0) (2026-10-30)


### Features

* **discord:** add send outcome functions that say what happened ([79bb916](https://github.com/mini-app-polis/common-python-utils/commit/79bb91607698bfe47223acd17d394bb2f19f4462))

# [7.4.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.3.0...v7.4.0) (2026-10-30)


### Features

* **notify:** treat a queued notify result as accepted ([61a0e60](https://github.com/mini-app-polis/common-python-utils/commit/61a0e60702b9e39abc2942a537039eaa3334c7f0))

# [7.3.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.2.0...v7.3.0) (2026-10-30)


### Features

* **contract:** NotifyRequest can mark a message as the contract suite's result ([e92700d](https://github.com/mini-app-polis/common-python-utils/commit/e92700d130ebd99b910d81c03de67b85cf75af7b))

# [7.2.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.1.1...v7.2.0) (2026-10-30)


### Features

* **asana:** AsanaClient reads a task's external id, creation time and history, and completes a task ([bb649da](https://github.com/mini-app-polis/common-python-utils/commit/bb649da0f9a4e4b7a0a9969b6bffc43d3aed8551))

## [7.1.1](https://github.com/mini-app-polis/common-python-utils/compare/v7.1.0...v7.1.1) (2026-10-29)


### Bug Fixes

* **contract:** probe the return-rate read now the development API serves it ([278e206](https://github.com/mini-app-polis/common-python-utils/commit/278e20673aeb19cc70053c54803483e64ba90d31))

# [7.1.0](https://github.com/mini-app-polis/common-python-utils/compare/v7.0.0...v7.1.0) (2026-10-29)


### Bug Fixes

* **contract:** skip the return-rate probe until the development API serves it ([6755e89](https://github.com/mini-app-polis/common-python-utils/commit/6755e898dffa888fad5148b22e161ba276a6aa09))


### Features

* **contract:** a read of how often a task moved to Ready came back out ([6798528](https://github.com/mini-app-polis/common-python-utils/commit/6798528b08925792209ea0365d8579bc340dd8a1))

# [7.0.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.36.0...v7.0.0) (2026-10-29)


* docs(readme)!: install examples for 7.x ([3cb4c7f](https://github.com/mini-app-polis/common-python-utils/commit/3cb4c7f3bc76b29ea318535f0f36fc89a9c84924))


### Features

* **activity:** group bursts, spell changes out, name people, and post nothing from development ([64c0eeb](https://github.com/mini-app-polis/common-python-utils/commit/64c0eebc34b78826e31908b599af46f5dd1a0e04))
* **api:** a catalog lookup by ingest track, the retag-music run mode, and a caller's own User-Agent ([a389643](https://github.com/mini-app-polis/common-python-utils/commit/a3896435b07846c44d6b1a22d933949edfe04f31))
* **api:** file-task, a command that files a manual task through POST /v1/tasks ([0975c26](https://github.com/mini-app-polis/common-python-utils/commit/0975c26d0a13975cfaa76eb425373e0ae9b0f3b1))
* **contract:** a manual task source, for tasks filed by hand from a working session ([22434d0](https://github.com/mini-app-polis/common-python-utils/commit/22434d062d8576e69f3296270625341ce4711aea))
* **pipeline_status:** run reports in labelled sections with counters in words, a short footer, and none from development ([caf0935](https://github.com/mini-app-polis/common-python-utils/commit/caf0935473cb5b6a2ed4886b0b2b952d53f2f07b))


### BREAKING CHANGES

* run report text is now labelled sections, one item a line, with counters in words instead of name=value, and a footer of the severity and a short run id; activity change messages are grouped per caller and route and spell changes out; nothing (run reports, changes, faults, announcements) is posted outside production.

# [6.36.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.35.0...v6.36.0) (2026-10-29)


### Features

* **asana:** read a task's assignee and rich body, and set or clear its assignee ([080219c](https://github.com/mini-app-polis/common-python-utils/commit/080219ce79249928c65bceb0daf2a67f0cdabe86))

# [6.35.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.34.0...v6.35.0) (2026-10-29)


### Features

* **drive:** DriveFacade.remove_permission removes a user's permissions on a file ([eccef8c](https://github.com/mini-app-polis/common-python-utils/commit/eccef8c5728fcbc1085264f33134c2c37d0afe99))

# [6.34.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.33.0...v6.34.0) (2026-10-29)


### Features

* **contract:** rotation-incident contract, rotation.incident message and incident client methods ([6432b96](https://github.com/mini-app-polis/common-python-utils/commit/6432b9613ebecfc47aae53caa11472f1484b8cea))

# [6.33.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.32.0...v6.33.0) (2026-10-28)


### Features

* **contract:** record when a grooming was sent and how many sends had nothing back ([3dfe2aa](https://github.com/mini-app-polis/common-python-utils/commit/3dfe2aadf1967183f1053f752bdc6d8a0fe8cc86))

# [6.32.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.31.0...v6.32.0) (2026-10-28)


### Features

* **api:** grooming budget-spent report contract and mark_grooming_budget_spent call ([c124524](https://github.com/mini-app-polis/common-python-utils/commit/c1245243a5e803acb5786e8cb92ef49c8650dda4))

# [6.31.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.30.0...v6.31.0) (2026-10-27)


### Features

* **contract:** add the provider-api rotation kind ([1f19eaa](https://github.com/mini-app-polis/common-python-utils/commit/1f19eaa276c0a24279460f575161cd6a4612f445))

# [6.30.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.29.0...v6.30.0) (2026-10-26)


### Features

* **contract:** add secret changes and a client method to list them ([f4dc7e1](https://github.com/mini-app-polis/common-python-utils/commit/f4dc7e1e54aa1fef2f9f3d9df8e500d16288cda3))

# [6.29.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.28.0...v6.29.0) (2026-10-26)


### Features

* **contract:** add the secret-rotation task source ([04afeef](https://github.com/mini-app-polis/common-python-utils/commit/04afeefdf94afdcb5fa684b32addbb0650c1170c))

# [6.28.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.27.0...v6.28.0) (2026-10-26)


### Features

* **contract:** add verification unchecked for rotations written with no automatic check ([cb5ce82](https://github.com/mini-app-polis/common-python-utils/commit/cb5ce82ab109f9aa64e6a925719e12c94eb142fe))

# [6.27.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.26.0...v6.27.0) (2026-10-26)


### Features

* **pipeline_status:** add RunReport.notice, which names items and makes a run notable without raising severity ([d628d73](https://github.com/mini-app-polis/common-python-utils/commit/d628d737a308f983379985bc420935dbc1454b6c))

# [6.26.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.25.0...v6.26.0) (2026-10-25)


### Features

* **contract:** add the rotation.job and rotation.sweep queue messages ([98933f1](https://github.com/mini-app-polis/common-python-utils/commit/98933f1777bdcaf80955047b5947228e2e1b8a50))

# [6.25.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.24.0...v6.25.0) (2026-10-25)


### Features

* **contract:** add secret rotation events and rotation requests ([41d4f66](https://github.com/mini-app-polis/common-python-utils/commit/41d4f666dbc9e91c45553fa96750099a77c6ec45))

# [6.24.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.23.0...v6.24.0) (2026-10-25)


### Features

* **contract:** add the task.update queue message ([be19602](https://github.com/mini-app-polis/common-python-utils/commit/be19602d1b59f3aec8994edb76940361e9786d38))

# [6.23.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.22.3...v6.23.0) (2026-10-25)


### Features

* **api:** grooming claim contract and claim_grooming / release_grooming_claim calls ([cb697cd](https://github.com/mini-app-polis/common-python-utils/commit/cb697cda6b20a443e0cccf72af3f0e4d7638c277))

## [6.22.3](https://github.com/mini-app-polis/common-python-utils/compare/v6.22.2...v6.22.3) (2026-10-25)


### Bug Fixes

* **deps:** bump the minor-and-patch group with 8 updates ([a418431](https://github.com/mini-app-polis/common-python-utils/commit/a4184311b3330a2e13f175eb1e8989b382a5f7cf))
* **deps:** bump types-requests from 2.33.0.20260906 to 2.33.0.20261006 ([e3c6128](https://github.com/mini-app-polis/common-python-utils/commit/e3c61282f0242558ab1fe7aebbd8b31433d0e0af))

## [6.22.2](https://github.com/mini-app-polis/common-python-utils/compare/v6.22.1...v6.22.2) (2026-10-24)


### Bug Fixes

* **contract:** drop the unused callers field, and describe the library in its own terms ([ee3f4dc](https://github.com/mini-app-polis/common-python-utils/commit/ee3f4dcb5c6a0c5fd4a02f10206a286ee6420b6b))

## [6.22.1](https://github.com/mini-app-polis/common-python-utils/compare/v6.22.0...v6.22.1) (2026-10-23)


### Bug Fixes

* **deps:** patch vulnerable dependencies (filelock) ([bc1b501](https://github.com/mini-app-polis/common-python-utils/commit/bc1b50104002362ff20c813abf9797d4c4ce39e7))
* **deps:** patch vulnerable dependencies (virtualenv) ([ebacf7e](https://github.com/mini-app-polis/common-python-utils/commit/ebacf7e0938503d4fa5e719bfc40035ad9aab587))

# [6.22.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.21.0...v6.22.0) (2026-10-23)


### Features

* **contract:** add the task.sweep queue message, whose payload may be omitted ([58661f8](https://github.com/mini-app-polis/common-python-utils/commit/58661f894086ee7d0a206dcecd6e13af336c58c1))

# [6.21.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.20.0...v6.21.0) (2026-10-23)


### Features

* **contract:** allow up to 25 children in a grooming proposal ([49f20e0](https://github.com/mini-app-polis/common-python-utils/commit/49f20e0b732a360a3ba1e8c0f40bb3b5c9b1aee9))

# [6.20.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.19.0...v6.20.0) (2026-10-23)


### Features

* **lambda-worker:** add the shared Lambda worker module and queue message envelope, and stamp run reports with the caller's version ([dae2742](https://github.com/mini-app-polis/common-python-utils/commit/dae274264c4051d681846f12d3302f2b71740b2e))

# [6.19.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.18.0...v6.19.0) (2026-10-23)


### Features

* **contract:** let a grooming proposal split its task into children, and add tags through the Asana client ([f7d5bea](https://github.com/mini-app-polis/common-python-utils/commit/f7d5beaaaa79a9449f77858695e363ddf7ce28c6))

# [6.18.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.17.0...v6.18.0) (2026-10-23)


### Features

* **contract:** let grooming name a task's executor and an agent run end as needing grooming ([17f6293](https://github.com/mini-app-polis/common-python-utils/commit/17f6293f2418e6a474014d4536fa6826d5cd6a32))

# [6.17.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.16.2...v6.17.0) (2026-10-23)


### Features

* **contract:** add agent-run records, spend and results ([3667e1b](https://github.com/mini-app-polis/common-python-utils/commit/3667e1b49085e71b8ced3c4df977ae5dceebdc78))

## [6.16.2](https://github.com/mini-app-polis/common-python-utils/compare/v6.16.1...v6.16.2) (2026-10-22)


### Bug Fixes

* **pipeline_status:** don't call a run with outcomes 'nothing to do' ([38f67f4](https://github.com/mini-app-polis/common-python-utils/commit/38f67f4e8ba246e27a71e8fe8c4093b0de8f7714))

## [6.16.1](https://github.com/mini-app-polis/common-python-utils/compare/v6.16.0...v6.16.1) (2026-10-22)


### Bug Fixes

* **contract:** pass Field defaults by keyword so type checkers see them ([25695c4](https://github.com/mini-app-polis/common-python-utils/commit/25695c47237db09df5d0db6d2168b2b25c11c000))

# [6.16.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.15.1...v6.16.0) (2026-10-22)


### Features

* **contract:** let a task draft carry Done when, Constraints and Effort ([8e70d08](https://github.com/mini-app-polis/common-python-utils/commit/8e70d089ffe6aae75708ac0268c550c4d4a892ce))

## [6.15.1](https://github.com/mini-app-polis/common-python-utils/compare/v6.15.0...v6.15.1) (2026-10-21)


### Bug Fixes

* **deps:** patch vulnerable dependencies (virtualenv) ([563b8b2](https://github.com/mini-app-polis/common-python-utils/commit/563b8b2bf535a56154a564ac33e603f4dac08803))

# [6.15.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.14.0...v6.15.0) (2026-10-21)


### Features

* **asana): read, rewrite, untag and comment on a task; feat(contract:** groomed fingerprint and the owner's answers ([aac78a0](https://github.com/mini-app-polis/common-python-utils/commit/aac78a0d983cf53398029534424e658dfc68c1f3))

# [6.14.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.13.0...v6.14.0) (2026-10-21)


### Features

* **contract:** grooming jobs and proposals between the task manager and the groomer ([16d8283](https://github.com/mini-app-polis/common-python-utils/commit/16d82831251705dedf6a94bae7bceb1a19bf4b56))

# [6.13.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.12.0...v6.13.0) (2026-10-21)


### Features

* **contract:** grooming records and paid grooming runs for the task board ([0829f80](https://github.com/mini-app-polis/common-python-utils/commit/0829f8075f4b22f15ed18abb1be96c45d66edfdb))

# [6.12.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.11.2...v6.12.0) (2026-10-21)


### Features

* **asana:** read a board's columns and tasks, and move a task between columns ([387023d](https://github.com/mini-app-polis/common-python-utils/commit/387023d562d8fc4a95c6c94923d7b51a3f0c0afd))

## [6.11.2](https://github.com/mini-app-polis/common-python-utils/compare/v6.11.1...v6.11.2) (2026-10-21)


### Bug Fixes

* **release:** retry PyPI's token exchange when it does not answer, and stop blaming the publisher for it ([d6026f5](https://github.com/mini-app-polis/common-python-utils/commit/d6026f513c98bab14a1ad6fc2bb6f0435377eac8))

## [6.11.1](https://github.com/mini-app-polis/common-python-utils/compare/v6.11.0...v6.11.1) (2026-10-21)


### Bug Fixes

* **deps:** patch vulnerable dependencies (virtualenv) ([da3dad1](https://github.com/mini-app-polis/common-python-utils/commit/da3dad1fcef9f3781aeb4daa89af2c1d39ad252a))

# [6.11.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.10.0...v6.11.0) (2026-10-21)


### Features

* **contract:** task sources for detected problems ([269edee](https://github.com/mini-app-polis/common-python-utils/commit/269edee960f4e3eaed1a557853075a812595cba6))

# [6.10.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.9.0...v6.10.0) (2026-10-20)


### Bug Fixes

* **deps:** bump certifi to 2026.10.19 (GHSA-6q48-6c7w-9gw2) ([2bc14e5](https://github.com/mini-app-polis/common-python-utils/commit/2bc14e5bda6e469e5ebb42903078acbbe5661126))


### Features

* **api:** task request contract and an Asana write gate ([2aa284e](https://github.com/mini-app-polis/common-python-utils/commit/2aa284e893d6fa9ab8d2f7ee4bf690f73c191214))
* **asana:** list a project's task names ([2a311c0](https://github.com/mini-app-polis/common-python-utils/commit/2a311c00fdc60b17946267885a1f7e7a42d9fc70))

# [6.9.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.8.0...v6.9.0) (2026-10-19)


### Bug Fixes

* **contract:** hold the thin endpoints out of the suite until the dev API serves them (MINI-101) ([72c0c46](https://github.com/mini-app-polis/common-python-utils/commit/72c0c464cc36c5031dfbc740a6067a675ef9e547))


### Features

* **contract:** thin entities and page-write origin for the wiki review (MINI-101) ([9b55f2b](https://github.com/mini-app-polis/common-python-utils/commit/9b55f2bb91ba02a3b7ac1c9ef2c78201572e8c28))

# [6.8.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.7.1...v6.8.0) (2026-10-18)


### Features

* **contract:** a wiki pages write names the pages created, changed and removed ([356d600](https://github.com/mini-app-polis/common-python-utils/commit/356d6002fac661fb715971376d9fc703dc7e61d6))

## [6.7.1](https://github.com/mini-app-polis/common-python-utils/compare/v6.7.0...v6.7.1) (2026-10-18)


### Bug Fixes

* **discord:** no rate-limit hold is longer than a minute, and a 429 logs what Discord said ([5b598ee](https://github.com/mini-app-polis/common-python-utils/commit/5b598eeaeddf7b8430109f4d08610b03186a3afa))

# [6.7.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.6.0...v6.7.0) (2026-10-18)


### Bug Fixes

* **api:** an HTML error page in an API error is summarised, not quoted whole ([b22fa10](https://github.com/mini-app-polis/common-python-utils/commit/b22fa106dfc77a2a55dc013db562114a531fd1ac))


### Features

* **api:** GETs back off before retrying, and the wiki export is read by ETag (MINI-106) ([7e37512](https://github.com/mini-app-polis/common-python-utils/commit/7e37512c19f716caf74674d90db094221094d24f))

# [6.6.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.5.0...v6.6.0) (2026-10-18)


### Features

* **api:** wiki pages name the slugs folded into them (MINI-100) ([69f94c9](https://github.com/mini-app-polis/common-python-utils/commit/69f94c933e076ff75b380fb53c94354b25f80121))

# [6.5.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.4.0...v6.5.0) (2026-10-17)


### Features

* **api:** wiki page documents contract and materialise job (MINI-96) ([56c5dc8](https://github.com/mini-app-polis/common-python-utils/commit/56c5dc8fea147ce0ef60fd332f95ff2dcfc0ef97))

# [6.4.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.3.0...v6.4.0) (2026-10-17)


### Features

* **api:** wiki jobs endpoint contract (MINI-95) ([d56923c](https://github.com/mini-app-polis/common-python-utils/commit/d56923c52e25d71b7a6b150621dc45995ea7e6cb))

# [6.3.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.2.0...v6.3.0) (2026-10-17)


### Features

* **api:** wiki curator state contract — links, facets, prose (MINI-89) ([48ec870](https://github.com/mini-app-polis/common-python-utils/commit/48ec870216d5d99fa1291a12acabb50b51dba5fb))

# [6.2.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.1.1...v6.2.0) (2026-10-16)


### Features

* **deadline:** add without_run_deadline() for cleanup that must outlive the run deadline ([ee35246](https://github.com/mini-app-polis/common-python-utils/commit/ee352462feec4142b6b10a036f92d716573360d6))

## [6.1.1](https://github.com/mini-app-polis/common-python-utils/compare/v6.1.0...v6.1.1) (2026-10-16)


### Bug Fixes

* **spotify:** bound the OAuth token refresh with a request timeout ([b9b5356](https://github.com/mini-app-polis/common-python-utils/commit/b9b5356af3618461cc92ed7b0f689a498c59e39a))

# [6.1.0](https://github.com/mini-app-polis/common-python-utils/compare/v6.0.1...v6.1.0) (2026-10-16)


### Features

* **deadline:** run deadline that Google and Spotify retries respect; bound the Spotify token refresh ([6d288ed](https://github.com/mini-app-polis/common-python-utils/commit/6d288ed7e4be94697b7727317164f42afba70a75))

## [6.0.1](https://github.com/mini-app-polis/common-python-utils/compare/v6.0.0...v6.0.1) (2026-10-16)


### Bug Fixes

* **google:** retry dropped TLS sessions ([45dad79](https://github.com/mini-app-polis/common-python-utils/commit/45dad7945bf127dc5c128565fa0adbed8f9cd843))

# [6.0.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.25.5...v6.0.0) (2026-10-16)


### Code Refactoring

* remove Prefect-era serve_with_retry, make_failure_hook and PREFECT_* effects ([c166b44](https://github.com/mini-app-polis/common-python-utils/commit/c166b44b28ee5de2776905c514aa3107851c47c2))


### BREAKING CHANGES

* mini_app_polis.serve_resilience (serve_with_retry),
pipeline_status.make_failure_hook, and Effect.PREFECT_TRIGGER /
Effect.PREFECT_SERVE are removed. environment.summary() no longer
reports prefect_trigger/prefect_serve gates.

## [5.25.5](https://github.com/mini-app-polis/common-python-utils/compare/v5.25.4...v5.25.5) (2026-10-16)


### Bug Fixes

* **logger:** write Railway structured JSON to stdout so log levels are read correctly ([029cc54](https://github.com/mini-app-polis/common-python-utils/commit/029cc546f7b5b6f1fd5c0c71d456189adab6b7b7))

## [5.25.4](https://github.com/mini-app-polis/common-python-utils/compare/v5.25.3...v5.25.4) (2026-10-15)


### Bug Fixes

* **logger:** redact Healthchecks.io ping credentials from request lines ([82f35cf](https://github.com/mini-app-polis/common-python-utils/commit/82f35cf24b2b2d021fdc2a7c88965fc9bc4f6f92))

## [5.25.3](https://github.com/mini-app-polis/common-python-utils/compare/v5.25.2...v5.25.3) (2026-10-12)


### Bug Fixes

* **deps:** bump the minor-and-patch group with 3 updates ([0599c5a](https://github.com/mini-app-polis/common-python-utils/commit/0599c5a3dacea67827bb5ddf240437a3087ea366))

## [5.25.2](https://github.com/mini-app-polis/common-python-utils/compare/v5.25.1...v5.25.2) (2026-10-11)


### Bug Fixes

* **google:** retry Google API calls on dropped connections ([a36c723](https://github.com/mini-app-polis/common-python-utils/commit/a36c7234928258693c6f9e29f05bc59aa37a1b2c))

## [5.25.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.25.0...v5.25.1) (2026-10-10)


### Bug Fixes

* **doppler:** validate CLI and API payloads through pydantic models ([0f3c3cb](https://github.com/mini-app-polis/common-python-utils/commit/0f3c3cb58b108a617a40124608eb8286d1118937))

# [5.25.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.24.1...v5.25.0) (2026-10-09)


### Features

* **spotify): raise SpotifyTokenExpired on invalid_grant without retrying and feat(doppler:** add DopplerClient.get_secret ([d5dcf78](https://github.com/mini-app-polis/common-python-utils/commit/d5dcf78f351cd8881e031537c8976ce5b818197b))

## [5.24.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.24.0...v5.24.1) (2026-10-09)


### Bug Fixes

* **doppler:** report non-JSON CLI output as an error, not a missing name ([5acc42a](https://github.com/mini-app-polis/common-python-utils/commit/5acc42afbfa7ec0c374ed78ae7aeed6dc7676e65))

# [5.24.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.23.1...v5.24.0) (2026-10-09)


### Features

* **doppler:** add DopplerClient and the check-doppler-keys console script ([4cb2886](https://github.com/mini-app-polis/common-python-utils/commit/4cb2886bff3fb946cd2eb472fb76343ae29fa643))

## [5.23.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.23.0...v5.23.1) (2026-10-08)


### Bug Fixes

* **deps:** bump the minor-and-patch group with 3 updates ([a862d1b](https://github.com/mini-app-polis/common-python-utils/commit/a862d1b4ea406a2754cd194b890bc4fc1aba2f30))

# [5.23.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.22.3...v5.23.0) (2026-10-07)


### Features

* shared Discord transport and activity notifications ([c0bc9c7](https://github.com/mini-app-polis/common-python-utils/commit/c0bc9c70834c00b85a4cd53f2d638b1fc12b5b4d))

## [5.22.3](https://github.com/mini-app-polis/common-python-utils/compare/v5.22.2...v5.22.3) (2026-10-07)


### Bug Fixes

* format the first sheet's columns and raise when Spotify rate limits exhaust retries ([e7b8863](https://github.com/mini-app-polis/common-python-utils/commit/e7b8863e75063edb6e74b09e8fcd3856106d30ea))

## [5.22.2](https://github.com/mini-app-polis/common-python-utils/compare/v5.22.1...v5.22.2) (2026-10-07)


### Bug Fixes

* **deps:** bump openai ([3de37d5](https://github.com/mini-app-polis/common-python-utils/commit/3de37d5ba1181480a08557813e0f351492e15fd9))

## [5.22.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.22.0...v5.22.1) (2026-10-06)


### Bug Fixes

* **timing:** count CPU-quota throttling apart from idle time ([782df62](https://github.com/mini-app-polis/common-python-utils/commit/782df62acb1562bbba0e211b81ba92a20c66277d))

# [5.22.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.21.0...v5.22.0) (2026-10-06)


### Features

* **timing:** per-invocation working vs waiting time, by service ([41a13ff](https://github.com/mini-app-polis/common-python-utils/commit/41a13ff5f34868e3d00334e7115cf8d04eaa5286))

# [5.21.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.20.2...v5.21.0) (2026-10-06)


### Features

* **ssm:** refresh settings per invocation and re-apply LOGGING_LEVEL ([ee22c34](https://github.com/mini-app-polis/common-python-utils/commit/ee22c34ab958d03de09b622cf6ad31249aff934c))

## [5.20.2](https://github.com/mini-app-polis/common-python-utils/compare/v5.20.1...v5.20.2) (2026-10-06)


### Bug Fixes

* **logger:** stop loading .env at import; secrets come from the environment (Doppler) ([9482a4f](https://github.com/mini-app-polis/common-python-utils/commit/9482a4ff13aadbaee350d191fac925563e90891d))
* **logger:** stop loading .env at import; secrets come from the environment (Doppler) ([0af28a0](https://github.com/mini-app-polis/common-python-utils/commit/0af28a0c5fca5f92f3c0f1eee27618411a458ee9))

## [5.20.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.20.0...v5.20.1) (2026-10-06)


### Bug Fixes

* **deps:** bump the minor-and-patch group with 3 updates ([82dd942](https://github.com/mini-app-polis/common-python-utils/commit/82dd94287720ebc31a36be38c2899ab5fdc4ba3b))

# [5.20.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.19.0...v5.20.0) (2026-10-05)


### Features

* **api): list sets; fix(spotify:** page playlist lookup, let clear_playlist raise ([c4d10b8](https://github.com/mini-app-polis/common-python-utils/commit/c4d10b8f8740a2bb234db22c6f3378701e85a20a))

# [5.19.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.18.1...v5.19.0) (2026-10-05)


### Features

* **google:** let the .m3u helpers raise when Drive cannot be listed ([6af1f9f](https://github.com/mini-app-polis/common-python-utils/commit/6af1f9fbcfef64a9dcad427d0c474cde72badef9))

## [5.18.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.18.0...v5.18.1) (2026-10-05)


### Bug Fixes

* **deps:** bump coverage ([234104b](https://github.com/mini-app-polis/common-python-utils/commit/234104b549d8e7ac68e9757c345de7bce4acd1b5))

# [5.18.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.17.0...v5.18.0) (2026-10-02)


### Features

* **google:** add reader sharing, appProperties tagging, file lookup, resumable upload and service-account construction to DriveFacade ([b739381](https://github.com/mini-app-polis/common-python-utils/commit/b739381a6083231eebd064bccf7ac56b872f66b5))

# [5.17.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.16.0...v5.17.0) (2026-09-30)


### Features

* **request-metrics:** log requests slower than a second with their route ([b6a8bee](https://github.com/mini-app-polis/common-python-utils/commit/b6a8bee510d39b578a95bdcb9ad47866a664d244))

# [5.16.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.15.4...v5.16.0) (2026-09-30)


### Features

* **api:** raise ApiUnavailable when the API cannot be reached ([f876bda](https://github.com/mini-app-polis/common-python-utils/commit/f876bda1a3ea6a15b9d1293f8a5e9b3953950c3b))

## [5.15.4](https://github.com/mini-app-polis/common-python-utils/compare/v5.15.3...v5.15.4) (2026-09-30)


### Bug Fixes

* **deps:** patch vulnerable dependencies (virtualenv) ([17b527f](https://github.com/mini-app-polis/common-python-utils/commit/17b527f57b45deafe77a7559448d9fe18db0497a))

## [5.15.3](https://github.com/mini-app-polis/common-python-utils/compare/v5.15.2...v5.15.3) (2026-09-30)


### Bug Fixes

* **deps:** require urllib3>=2.8.0 for CVE-2026-97687, CVE-2026-97688, CVE-2026-97689 ([73cb9ca](https://github.com/mini-app-polis/common-python-utils/commit/73cb9ca85046d0a9f79a7fda112841ebbcfed110))

## [5.15.2](https://github.com/mini-app-polis/common-python-utils/compare/v5.15.1...v5.15.2) (2026-09-29)


### Bug Fixes

* **deps:** require oauthlib>=4.0.0 for CVE-2026-49265 ([a5bb7fd](https://github.com/mini-app-polis/common-python-utils/commit/a5bb7fd45ae0127c1ee1ee670905c3cb9764bbeb))

## [5.15.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.15.0...v5.15.1) (2026-09-29)


### Bug Fixes

* **pipeline_status:** send run reports through the typed notify client ([f12f26d](https://github.com/mini-app-polis/common-python-utils/commit/f12f26d54f2f50bdfba22cab520d9ad1b053edf2))

# [5.15.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.14.1...v5.15.0) (2026-09-29)


### Features

* **request-metrics:** publish API request latency and error counts to CloudWatch ([be1e596](https://github.com/mini-app-polis/common-python-utils/commit/be1e596720c7994a50257fec156ba5b0f602a9f2))

## [5.14.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.14.0...v5.14.1) (2026-09-29)


### Bug Fixes

* **api:** send typed request fields under their wire aliases ([0aa42d4](https://github.com/mini-app-polis/common-python-utils/commit/0aa42d4447a10af43a7e74b4a26f876ab6f00905))
* **deps:** bump oauthlib to 4.0.0 for CVE-2026-49265 ([8a3dd11](https://github.com/mini-app-polis/common-python-utils/commit/8a3dd115889530c001332fdfd0222a73b98ed0b2))

# [5.14.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.13.2...v5.14.0) (2026-09-29)


### Features

* **api:** add typed contract catalog and client methods for fleet endpoints ([7b7c5f4](https://github.com/mini-app-polis/common-python-utils/commit/7b7c5f4dd99fd1a247d3a70a1b60a5f9b7b310f0))

## [5.13.2](https://github.com/mini-app-polis/common-python-utils/compare/v5.13.1...v5.13.2) (2026-09-28)


### Bug Fixes

* **deps:** bump the python-minor-and-patch group with 4 updates ([36d9c2d](https://github.com/mini-app-polis/common-python-utils/commit/36d9c2d067d5c164993d7d83f2bb909f73e81af3))

## [5.13.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.13.0...v5.13.1) (2026-09-24)


### Bug Fixes

* accept raw newlines in GOOGLE_CREDENTIALS_JSON ([85d8c5c](https://github.com/mini-app-polis/common-python-utils/commit/85d8c5c822414e86d1b15fb74c28644022918e7b))

# [5.13.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.12.1...v5.13.0) (2026-09-24)


### Features

* load Lambda secrets from SSM Parameter Store ([41959e8](https://github.com/mini-app-polis/common-python-utils/commit/41959e88cfd13c27cb875e54c731f9f6e8e97a46))

## [5.12.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.12.0...v5.12.1) (2026-09-23)


### Bug Fixes

* **logger:** redact secrets carried in URL paths from httpx log lines ([af72f08](https://github.com/mini-app-polis/common-python-utils/commit/af72f080c485042c421278348544f1ee274fec55))

# [5.12.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.11.0...v5.12.0) (2026-09-23)


### Features

* ship py.typed ([02ecd53](https://github.com/mini-app-polis/common-python-utils/commit/02ecd5301baa9a5bbbf5506a71e44423e374fe68))

# [5.11.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.10.2...v5.11.0) (2026-09-22)


### Features

* **llm:** honour timeout_s and max_retries on the Anthropic client ([f4b4726](https://github.com/mini-app-polis/common-python-utils/commit/f4b472613f5a7d25eb10cc9694b02a38e783ce6a))

## [5.10.2](https://github.com/mini-app-polis/common-python-utils/compare/v5.10.1...v5.10.2) (2026-09-21)


### Bug Fixes

* **logger:** apply LOGGING_LEVEL when the host already configured root ([668b164](https://github.com/mini-app-polis/common-python-utils/commit/668b1641bfee23823ed31dc1ea99aac6017d5df9))

## [5.10.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.10.0...v5.10.1) (2026-09-21)


### Bug Fixes

* **deps:** bump the python-minor-and-patch group with 4 updates ([ff9e79a](https://github.com/mini-app-polis/common-python-utils/commit/ff9e79aa571ca284828696ca14066c5f8208fdad))

# [5.10.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.9.1...v5.10.0) (2026-09-15)


### Bug Fixes

* **deps:** bump the python-minor-and-patch group with 4 updates ([a2b82d7](https://github.com/mini-app-polis/common-python-utils/commit/a2b82d71d2afdeea232aca3ace7d5330e24d6539))


### Features

* **pipeline-status:** let a caller supply its own run id ([246b6ef](https://github.com/mini-app-polis/common-python-utils/commit/246b6efe7186b3295a48a6862902926b89301c6c))

## [5.9.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.9.0...v5.9.1) (2026-09-13)


### Bug Fixes

* calling eval on release ([2437b01](https://github.com/mini-app-polis/common-python-utils/commit/2437b01bcb87820b86548129e150c6d94db82fa7))

# [5.9.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.8.0...v5.9.0) (2026-09-11)


### Features

* verb status and duration added ([61a85e7](https://github.com/mini-app-polis/common-python-utils/commit/61a85e775b6e5a44a35e97698fb1f7eedd1d276b))

# [5.8.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.7.1...v5.8.0) (2026-09-11)


### Features

* gate prefect serve on the environment ([bf856a3](https://github.com/mini-app-polis/common-python-utils/commit/bf856a3db69bbc12281d788ba1d99fd83e21af54))

## [5.7.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.7.0...v5.7.1) (2026-09-10)


### Bug Fixes

* **pipeline-status:** gate delivery on the environment's own base URL ([04e34d4](https://github.com/mini-app-polis/common-python-utils/commit/04e34d46e54610aaadd8a4390739a63950353409))

# [5.7.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.6.0...v5.7.0) (2026-09-10)


### Features

* **pipeline-status:** mark non-production run reports in Discord ([eb2eb87](https://github.com/mini-app-polis/common-python-utils/commit/eb2eb87832050ae5cf7269c177e8b20170dc83a7))

# [5.6.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.5.1...v5.6.0) (2026-09-10)


### Features

* **environment:** add fleet environment resolver and effect gates ([ea15273](https://github.com/mini-app-polis/common-python-utils/commit/ea15273eac058fd20a2d60c7c7f30663f09c853a))

## [5.5.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.5.0...v5.5.1) (2026-09-10)


### Bug Fixes

* **deps:** bump anthropic in the python-minor-and-patch group ([6a0ab6c](https://github.com/mini-app-polis/common-python-utils/commit/6a0ab6c006f78e96d2bfdc73ea2361a4384365f6))
* **deps:** bump types-requests from 2.33.0.20260712 to 2.33.0.20260906 ([3b18223](https://github.com/mini-app-polis/common-python-utils/commit/3b182231ddc0839f8d3c65d3fe199e72fd06e75e))

# [5.5.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.4.0...v5.5.0) (2026-09-10)


### Features

* **spotify:** trim any playlist by id, and trim it all the way down ([6e1631c](https://github.com/mini-app-polis/common-python-utils/commit/6e1631c35e7d9aa3038578e28e859d57f29dfcd9))

# [5.4.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.3.2...v5.4.0) (2026-09-09)


### Features

* **google:** add trash_file for callers that cannot permanently delete ([d5f8a83](https://github.com/mini-app-polis/common-python-utils/commit/d5f8a83b4b0dd1bc2600ff4e301b208d3d6583ab))

## [5.3.2](https://github.com/mini-app-polis/common-python-utils/compare/v5.3.1...v5.3.2) (2026-09-09)


### Bug Fixes

* **logger:** default to INFO and never log credentials at DEBUG ([1f5face](https://github.com/mini-app-polis/common-python-utils/commit/1f5faceb203818d59c3aa3db6496381f9b48f972))

## [5.3.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.3.0...v5.3.1) (2026-09-09)


### Bug Fixes

* **asana:** send workspace as the container when creating into a section ([0b8ec0d](https://github.com/mini-app-polis/common-python-utils/commit/0b8ec0dcead653a69ff2f86c5dae2bad16ecd6c8))

# [5.3.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.2.0...v5.3.0) (2026-09-09)


### Features

* **asana:** add Asana client with external-id idempotency ([6baa58a](https://github.com/mini-app-polis/common-python-utils/commit/6baa58aa24415e3e1e5bd66296cc4213976e788a))

# [5.2.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.1.3...v5.2.0) (2026-09-09)


### Features

* **pipeline-status:** add RunReport, a run-scoped accumulator for issues and counters ([5ad012f](https://github.com/mini-app-polis/common-python-utils/commit/5ad012f02f686b0654e3c20984cc2ac0bbfd3520))

## [5.1.3](https://github.com/mini-app-polis/common-python-utils/compare/v5.1.2...v5.1.3) (2026-09-08)


### Bug Fixes

* ci ([29a6547](https://github.com/mini-app-polis/common-python-utils/commit/29a65470472e8380eb98c72739feafe3d2f3c1c9))
* ci ([83b5b33](https://github.com/mini-app-polis/common-python-utils/commit/83b5b33e2fd23a249eb20f4a21bd829a7553f8ed))
* open ai interface ([a9d43d9](https://github.com/mini-app-polis/common-python-utils/commit/a9d43d972c0e727a16d94d961e130b90b1465eb5))

## [5.1.2](https://github.com/mini-app-polis/common-python-utils/compare/v5.1.1...v5.1.2) (2026-09-08)


### Bug Fixes

* **deps:** bump google-auth in the python-minor-and-patch group ([c0000ee](https://github.com/mini-app-polis/common-python-utils/commit/c0000ee5c53b742e65c4b0e04941c6a0ca0a931e))

## [5.1.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.1.0...v5.1.1) (2026-09-08)


### Bug Fixes

* allowing success run notifications ([b1d0668](https://github.com/mini-app-polis/common-python-utils/commit/b1d0668e6cd46f38845f0b6c6eacefa7535ddb72))

# [5.1.0](https://github.com/mini-app-polis/common-python-utils/compare/v5.0.2...v5.1.0) (2026-09-08)


### Features

* adding client implementation for notifications to apply to cogs ([44fba4e](https://github.com/mini-app-polis/common-python-utils/commit/44fba4e510ec77be9d536530d63fe46f4158b741))

## [5.0.2](https://github.com/mini-app-polis/common-python-utils/compare/v5.0.1...v5.0.2) (2026-09-06)


### Bug Fixes

* **release:** source the version from a committed file instead of pyproject.toml ([495af33](https://github.com/mini-app-polis/common-python-utils/commit/495af331b64816acca95b4a4e00dc97a53b2167a))

## [5.0.1](https://github.com/mini-app-polis/common-python-utils/compare/v5.0.0...v5.0.1) (2026-09-05)


### Bug Fixes

* **release:** verify PyPI trusted publishing before bumping the version ([27d2d6b](https://github.com/mini-app-polis/common-python-utils/commit/27d2d6b5f7bede9927fd12781e5e4b19632563c7))

# [5.0.0](https://github.com/mini-app-polis/common-python-utils/compare/v4.2.1...v5.0.0) (2026-09-05)


* feat!: publish to PyPI as miniapppolis-common-utils ([bd1b5d0](https://github.com/mini-app-polis/common-python-utils/commit/bd1b5d026ee3af19fe751663d7d95073cd6034d8))


### Bug Fixes

* **git:** never three-way merge a lockfile ([d763070](https://github.com/mini-app-polis/common-python-utils/commit/d763070263baabb2a5c73ac54d8731ab4c33146d))


### BREAKING CHANGES

* the distribution is named miniapppolis-common-utils.
Anything declaring common-python-utils, including by git ref, must be
updated. See docs/pypi-package-publishing.md.

## [4.2.1](https://github.com/mini-app-polis/common-python-utils/compare/v4.2.0...v4.2.1) (2026-09-04)


### Bug Fixes

* **deps:** bump mypy from 1.20.2 to 2.3.1 ([1de6340](https://github.com/mini-app-polis/common-python-utils/commit/1de634093b6dedc3404eabb166cc01f9e65aef5d))

# [4.2.0](https://github.com/mini-app-polis/common-python-utils/compare/v4.1.0...v4.2.0) (2026-09-04)


### Bug Fixes

* **api:** stop discarding a query string written into the path ([3b8474b](https://github.com/mini-app-polis/common-python-utils/commit/3b8474b3707dcf37cf2da0530a9e7a4887442716))


### Features

* **deps:** automate dependency updates ([3914533](https://github.com/mini-app-polis/common-python-utils/commit/3914533120b6375787960cda39f59ace45a39ef5))

# [4.1.0](https://github.com/mini-app-polis/common-python-utils/compare/v4.0.2...v4.1.0) (2026-09-03)


### Features

* **security:** call the shared security workflow, clear 22 advisories ([f4cc791](https://github.com/mini-app-polis/common-python-utils/commit/f4cc791a5671e916b2969b5bdb78937c78ae1189))

## [4.0.2](https://github.com/mini-app-polis/common-python-utils/compare/v4.0.1...v4.0.2) (2026-09-02)


### Bug Fixes

* **release:** re-lock as part of the release ([4f4e60e](https://github.com/mini-app-polis/common-python-utils/commit/4f4e60e3089e015ca0649c20341ba860b003327e))

## [4.0.1](https://github.com/mini-app-polis/common-python-utils/compare/v4.0.0...v4.0.1) (2026-09-02)


### Bug Fixes

* **deps:** re-lock after the 4.0.0 release ([2694b5f](https://github.com/mini-app-polis/common-python-utils/commit/2694b5fb13f3685c5b07d0f47b30645cc44e49ec))

# [4.0.0](https://github.com/mini-app-polis/common-python-utils/compare/v3.2.0...v4.0.0) (2026-09-02)


### Features

* **api:** remove Clerk M2M token minting ([ac5a009](https://github.com/mini-app-polis/common-python-utils/commit/ac5a009102a1c48351623b38434d4690db8a2007))


### BREAKING CHANGES

* **api:** KaianoApiClient no longer accepts machine_secret and no
longer reads KAIANO_API_CLERK_MACHINE_SECRET. Callers must pass machine_name
(or api_key). A cog without a key now fails rather than falling back to the
shared fleet identity — that fallback is what made every cog
indistinguishable in the first place.

# [3.2.0](https://github.com/mini-app-polis/common-python-utils/compare/v3.1.1...v3.2.0) (2026-09-02)


### Features

* **api:** derive each machine's API key from its name ([b156cda](https://github.com/mini-app-polis/common-python-utils/commit/b156cda02b9120b42142f517a06fe58c10597670))

## [3.1.1](https://github.com/mini-app-polis/common-python-utils/compare/v3.1.0...v3.1.1) (2026-09-02)


### Bug Fixes

* finalizing identity procresses ([dac566d](https://github.com/mini-app-polis/common-python-utils/commit/dac566da76563ca90d3d5c5f89f36b5ea61fc9bb))

# [3.1.0](https://github.com/mini-app-polis/common-python-utils/compare/v3.0.0...v3.1.0) (2026-08-19)


### Bug Fixes

* tests ([b7c5ee6](https://github.com/mini-app-polis/common-python-utils/commit/b7c5ee6a45d9138132f7c369e17ceb03ec88a56c))


### Features

* **pipeline-status:** allow CRITICAL as a self-reported severity ([5ea69f7](https://github.com/mini-app-polis/common-python-utils/commit/5ea69f7520592bbc24f9a9bc77a8612217904c6d))

# [3.0.0](https://github.com/mini-app-polis/common-python-utils/compare/v2.6.1...v3.0.0) (2026-05-27)


### Bug Fixes

* pipeline status ([ce10f25](https://github.com/mini-app-polis/common-python-utils/commit/ce10f25f632231bfa0da6e0711e5a96ba75a27ab))
* pipeline status ([1eb932a](https://github.com/mini-app-polis/common-python-utils/commit/1eb932a6343be57882cee517027bb35bf4d5ae2d))


### Features

* configurable max_tokens with truncation detection in LLM clients ([131fbd7](https://github.com/mini-app-polis/common-python-utils/commit/131fbd7765abfb76225650c986fdf8a9fb2784cc))


### BREAKING CHANGES

* callers that previously caught LLMValidationError for
truncation will need to catch LLMTruncationError instead. The base
LLMError still catches both. The default max_tokens has doubled from
8192 to 16384, which may affect API costs for callers that were
relying on the implicit cap.

Co-authored-by: Cursor <cursoragent@cursor.com>

## [2.6.1](https://github.com/mini-app-polis/common-python-utils/compare/v2.6.0...v2.6.1) (2026-05-17)


### Bug Fixes

* updated for transcript cof eval support ([b04e024](https://github.com/mini-app-polis/common-python-utils/commit/b04e024ce49014937612d100d698490c6ed6fbfc))

# [2.6.0](https://github.com/mini-app-polis/common-python-utils/compare/v2.5.0...v2.6.0) (2026-05-17)


### Features

* common pipeline eval structure moving to common ([d15df57](https://github.com/mini-app-polis/common-python-utils/commit/d15df575557bb1ff6c3b71195a27c2cb59f2cce4))

# [2.5.0](https://github.com/mini-app-polis/common-python-utils/compare/v2.4.2...v2.5.0) (2026-04-18)


### Features

* finalizing on opaque m2m tokens ([93fac4d](https://github.com/mini-app-polis/common-python-utils/commit/93fac4d82f47d402cbda57da8864f55b08db628c))

## [2.4.2](https://github.com/mini-app-polis/common-python-utils/compare/v2.4.1...v2.4.2) (2026-04-17)


### Bug Fixes

* debug warning ([9363d91](https://github.com/mini-app-polis/common-python-utils/commit/9363d9115dbea4986c650cf53178434d3ed2a0cb))

## [2.4.1](https://github.com/mini-app-polis/common-python-utils/compare/v2.4.0...v2.4.1) (2026-04-17)


### Bug Fixes

* debug ([6c9b474](https://github.com/mini-app-polis/common-python-utils/commit/6c9b474602e6fe6f546e270e58fc387753b25a92))

# [2.4.0](https://github.com/mini-app-polis/common-python-utils/compare/v2.3.0...v2.4.0) (2026-04-17)


### Features

* finishing the proper implementation of auth through clerk ([5ec090e](https://github.com/mini-app-polis/common-python-utils/commit/5ec090ec2c63fe6907a4f5ecf144e263d7379498))

# [2.3.0](https://github.com/mini-app-polis/common-python-utils/compare/v2.2.0...v2.3.0) (2026-04-17)


### Features

* updating m2m auth ([bdafc21](https://github.com/mini-app-polis/common-python-utils/commit/bdafc218ae267f73c6685e438d884b0bfc4ddc8e))

# [2.2.0](https://github.com/mini-app-polis/common-python-utils/compare/v2.1.3...v2.2.0) (2026-04-17)


### Features

* upgrading auth to m2m clerk pattern ([9512b0c](https://github.com/mini-app-polis/common-python-utils/commit/9512b0c4c7ad8c28405389ba1795f84f809eb0ea))

## [2.1.3](https://github.com/mini-app-polis/common-python-utils/compare/v2.1.2...v2.1.3) (2026-04-02)


### Bug Fixes

* docstrings, explicit CI coverage, and package identity docs (DOC-006, DOC-009, TEST-006) ([e8e2322](https://github.com/mini-app-polis/common-python-utils/commit/e8e2322bc3b9976dfe82aa6b6fa7d04c00e6152f))
* remove literal URL from docstring to clear evaluator false positive ([b796e6b](https://github.com/mini-app-polis/common-python-utils/commit/b796e6b4cae304c0d4d635e652a94aadcf598e6b))

## [2.1.2](https://github.com/mini-app-polis/common-python-utils/compare/v2.1.1...v2.1.2) (2026-04-02)


### Bug Fixes

* latest ([0557c55](https://github.com/mini-app-polis/common-python-utils/commit/0557c5546c6509322710250dfa8925e9a833957c))

## [2.1.1](https://github.com/mini-app-polis/common-python-utils/compare/v2.1.0...v2.1.1) (2026-03-28)


### Bug Fixes

* fix ([768a508](https://github.com/mini-app-polis/common-python-utils/commit/768a508cad7b423e7b4cd70b2f4571eeb070de32))

# [2.1.0](https://github.com/mini-app-polis/common-python-utils/compare/v2.0.0...v2.1.0) (2026-03-27)


### Features

* add music normalization module ([9ca9bfb](https://github.com/mini-app-polis/common-python-utils/commit/9ca9bfbd15d75f1ca7277b21924b280b46857e47))

# [2.0.0](https://github.com/mini-app-polis/common-python-utils/compare/v1.3.0...v2.0.0) (2026-03-27)


* feat!: rename import namespace from kaiano to mini_app_polis ([642cafa](https://github.com/mini-app-polis/common-python-utils/commit/642cafa2ebe37e96704a350ebec1708abd4dd54b))


### BREAKING CHANGES

* all imports change from `from kaiano.x` to `from mini_app_polis.x`

Made-with: Cursor

# [2.0.0] — Breaking: import namespace renamed kaiano → mini_app_polis

All imports change from `from kaiano.x` to `from mini_app_polis.x`.

# [1.3.0](https://github.com/mini-app-polis/common-python-utils/compare/v1.2.0...v1.3.0) (2026-03-27)


### Bug Fixes

* build ([f0573b3](https://github.com/mini-app-polis/common-python-utils/commit/f0573b31d7265d744b114396db5341e07f8c7f8a))


### Features

* reverting auth ([6e6d013](https://github.com/mini-app-polis/common-python-utils/commit/6e6d013b0e6abb90920f85d77073165891da9338))

# [1.2.0](https://github.com/mini-app-polis/common-python-utils/compare/v1.1.2...v1.2.0) (2026-03-27)


### Features

* adding clerk functionality ([02bb6bf](https://github.com/mini-app-polis/common-python-utils/commit/02bb6bf3aee963570c10282374b8ec784c6431d4))
* adding clerk functionality ([fb5abe6](https://github.com/mini-app-polis/common-python-utils/commit/fb5abe6871b689afa613a63548f230cd76bd5c2b))

## [1.1.2](https://github.com/mini-app-polis/common-python-utils/compare/v1.1.1...v1.1.2) (2026-03-27)


### Bug Fixes

* removing warning ([cfe5206](https://github.com/mini-app-polis/common-python-utils/commit/cfe52063457137b3d0058804c3a125e4eb70db0f))

## [1.1.1](https://github.com/mini-app-polis/common-python-utils/compare/v1.1.0...v1.1.1) (2026-03-27)


### Bug Fixes

* removing warning ([baa2475](https://github.com/mini-app-polis/common-python-utils/commit/baa2475e8d19e3e4eca3c56c0078fabef6844db3))

# [1.1.0](https://github.com/mini-app-polis/common-python-utils/compare/v1.0.0...v1.1.0) (2026-03-27)


### Features

* cleanup and align with ecosystem standards ([c43bdbf](https://github.com/mini-app-polis/common-python-utils/commit/c43bdbfecad43558bedf240673f73dc9060f03fd))

# 1.0.0 (2026-03-27)


### Features

* breaking change: cleaning up for build ([2552043](https://github.com/mini-app-polis/common-python-utils/commit/25520430dc22508ea98b351b1d9c7c73c2e739cf))
