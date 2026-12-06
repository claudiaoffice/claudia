# Changelog of claudia-language

Newest first. The format follows [Keep a Changelog](https://keepachangelog.com/); versions follow the versioning
policy (`docs/versioning.md`). While the major version is 0, a minor version may break the API.

## [0.1.0] - 2026-12-06

The language packages the writing tools read (E17.9, D1846, D1852).

### Added
- `read_languages(folder)` and `Languages`: the packages in the subfolders of a folder, and those left out with the
  reason; `package_for(tag)` and `dictionary_for(tag)` find the package and the regional dictionary for a text's
  language (plain `en` is `en-GB`, a region without its own dictionary takes the language's first).
- `read_package(folder)`, `LanguagePackage` and `PackageError`: one package (`package.json`, Hunspell dictionaries
  with Claudia's additions merged in on load and a forbidden list, a WN-LMF thesaurus, a Zipf frequency list, word
  lists and the notice of every source), every part read at once so a damaged file is found at start.
- The parts code reaches a package through: `Dictionary` (`is_right`, `alternatives`, `stems`), `Thesaurus`
  (`senses`, with `Sense`), `Splitter` (`split`, with `Segment`; the Unicode word rules), `Frequencies` (`zipf`),
  `WordLists` (`names`, `words`), and `Notice`.
- `claudia_language.testing`: small German and English packages for tests.
