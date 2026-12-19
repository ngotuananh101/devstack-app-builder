<?php

namespace StaticPHP\Artifact {
    class ArtifactDownloader {
        public function getRetry(): int { return 0; }
    }
}

namespace StaticPHP\Artifact\Downloader {
    class DownloadResult {
        public static function archive($filename, $config, $extract, $version, $downloader, $verified = false): object
        {
            return new self($verified);
        }

        public function __construct(public bool $verified) {}
    }
}

namespace StaticPHP\Artifact\Downloader\Type {
    interface DownloadTypeInterface {}
    interface CacheMatchInterface {}
}

namespace StaticPHP\Exception {
    class DownloaderException extends \RuntimeException {}
}

namespace {
    use StaticPHP\Artifact\ArtifactDownloader;
    use StaticPHP\Artifact\Downloader\Type\Url;
    use StaticPHP\Exception\DownloaderException;

    define('DOWNLOAD_PATH', $argv[1]);
    require DOWNLOAD_PATH . '/Url.php';

    function logger(): object {
        return new class { public function debug($message): void {} };
    }
    function default_shell(): object {
        return new class {
            public function executeCurlDownload($url, $path, $retries): void {
                file_put_contents($path, $GLOBALS['body']);
            }
        };
    }

    $config = ['url' => 'https://example.invalid/pinned.zip', 'sha256' => hash('sha256', 'pinned bytes')];
    $path = DOWNLOAD_PATH . '/pinned.zip';
    $downloader = new ArtifactDownloader();
    $url = new Url();
    if ($argv[2] === 'cache') {
        $lock = ['filename' => 'pinned.zip', 'cache_type' => 'archive', 'extract' => null, 'config' => $config];
        file_put_contents($path, 'pinned bytes');
        $valid = $url->cacheMatches('fixture', $config, $lock, $downloader);
        file_put_contents($path, 'changed bytes');
        $changed = $url->cacheMatches('fixture', $config, $lock, $downloader);
        file_put_contents($path, 'pinned bytes');
        $lock['filename'] = 'different.zip';
        $wrong_name = $url->cacheMatches('fixture', $config, $lock, $downloader);
        print json_encode(compact('valid', 'changed', 'wrong_name'));
    } else {
        $body = $argv[2] === 'valid' ? 'pinned bytes' : 'changed bytes';
        try {
            $verified = $url->download('fixture', $config, $downloader)->verified;
        } catch (DownloaderException $e) {
            if (!str_contains($e->getMessage(), 'SHA-256')) {
                throw $e;
            }
            $verified = false;
        }
        print json_encode(['verified' => $verified, 'cached' => is_file($path),
            'temporary' => glob(DOWNLOAD_PATH . '/.pinned-*') !== []]);
    }
}
