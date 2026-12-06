PORTNAME=	centrifugo
DISTVERSIONPREFIX=	v
DISTVERSION=	6.10.4
CATEGORIES=	net

MAINTAINER=	ports@FreeBSD.org
COMMENT=	Real-time messaging server (AzuraCast native candidate)
WWW=		https://centrifugal.dev/

LICENSE=	APACHE20
LICENSE_FILE=	${WRKSRC}/LICENSE

USES=		go:1.27,modules
GO_MODULE=	github.com/centrifugal/centrifugo/v6
GO_TARGET=	.:centrifugo
CGO_ENABLED=	0
GO_LDFLAGS=	-X github.com/centrifugal/centrifugo/v6/internal/build.Version=${DISTVERSION} \
		-X github.com/centrifugal/centrifugo/v6/internal/build.ReleaseTime=1796065979

PLIST_FILES=	bin/centrifugo

# The published module zip was compared file-for-file with preserved commit
# 92e02bd5ef29d2684f41c40e9e5bd8cac2865575. Refuse dependency-file drift.
pre-build:
	@test "$$(${SHA256} -q ${WRKSRC}/go.mod)" = "7bb619d1ebd91d9bdc36db78d227a82a417b2743156ffd4fd62af7792d3f721c"
	@test "$$(${SHA256} -q ${WRKSRC}/go.sum)" = "5771a4d135460f9a391be94708ef0ad9acae30507c1e410cf8e602450d63a98a"

# Version stamping is part of the upstream release recipe, not a source patch.
post-build:
	@${GO_WRKDIR_BIN}/centrifugo version | ${GREP} -F "Centrifugo v${DISTVERSION} (Go version:"

.include <bsd.port.mk>
