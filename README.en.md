<div align="center">

# Dorost · درست

[فارسی](README.fa.md) · **English** · [العربية](README.ar.md)

[Website](https://artlesshand.github.io/dorost-font/index-en.html) · [Installation](https://artlesshand.github.io/dorost-font/guide-en.html) · [Build](compiler/README.md) · [Contribute](CONTRIBUTING.md) · [Report an issue](https://github.com/artlesshand/dorost-font/issues/new/choose)

</div>

Dorost marks possible errors as you type in Persian. The OpenType font contains the rules. Switching fonts hides the marks and leaves the original text intact.

## Which font should I use?

### <img src="media/edition-general.svg" width="26" alt=""> Writing · نگارش

Checks spaces, Persian half-spaces, punctuation, common mix-ups between final ه and kasra, and Arabic ي, ك and digits ٤٥٦ in Persian text. For example, it flags «مینویسم» so you can write «می‌نویسم».

[Download Writing](https://artlesshand.github.io/dorost-font/dorost-en.html#download) · [Try in your browser](https://artlesshand.github.io/dorost-font/dorost-en.html#play) · [Test results](https://artlesshand.github.io/dorost-font/report.html)

### <img src="media/edition-spelling.svg" width="26" alt=""> Spelling · املا

A larger desktop font that marks misspellings and shows suggestions below them. For example, it shows «تلویزیون» beneath «تلیزون». Some rules check nearby words. The font does not interpret the sentence’s meaning.

[Download Spelling](https://artlesshand.github.io/dorost-font/spelling-en.html#download) · [Test results](https://artlesshand.github.io/dorost-font/spelling-report.html)

Each edition offers **Underline** and **Highlight**. Choose the download for your app and operating system. In Word for Mac, start from a copy of the supplied document.

## How it works

The shaping engine uses GSUB rules to select alternative glyphs. COLR defines their layers and CPAL supplies the warning colors.

[Inside Writing](https://artlesshand.github.io/dorost-font/engineering.html) · [Inside Spelling](https://artlesshand.github.io/dorost-font/spelling-engineering.html)

## Build and contribute

[Fork the repository](https://github.com/artlesshand/dorost-font/fork) and follow the [build guide](compiler/README.md). The compiler and complete stable rule sets for Writing 4.002 and Spelling 1.300 are included. The separate Windows Spelling 1.312 RC preview needs additional development inputs and is excluded from this build.

[Contribute a test or fix](CONTRIBUTING.md) or [report an issue](https://github.com/artlesshand/dorost-font/issues/new/choose) with a short example and its correction. Remove private information first.

## Licenses

[Compiler code · MIT](compiler/LICENSE) · [Adapted lexical data · CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

Dorost builds on [Estedad](https://github.com/aminabedi68/Estedad) and [Vazirmatn](https://github.com/rastikerdar/vazirmatn). When redistributing fonts, retain the [SIL OFL 1.1](OFL.txt) and [Estedad license](Estedad-OFL.txt) files and the [Writing](NOTICES.txt) and [Spelling](spelling/NOTICES.txt) notices.
