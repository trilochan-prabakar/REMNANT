"""Cross-feature regression tests for the completed Phase 10 controls."""
import asyncio

import httpx

from remnant.v4.identity.discovery import (
    IdentityDimension,
    IdentityDimensionLocation,
    ProbeRequest,
    ProbeResponse,
)
from remnant.v4.identity.experiment import PairwiseInteractionExperimentRunner
from remnant.v4.origin.lab import OriginLab


def test_pairwise_auth_schedule_runner_observes_origin_response_policy_controls():
    async def scenario():
        lab = OriginLab()
        lab.grant("synthetic-probe", "phase10-report")
        lab.set_principal_response_header(
            "synthetic-probe", "phase10-report", "Set-Cookie", "session=synthetic-probe; HttpOnly"
        )
        lab.configure_response_policy(
            "phase10-report",
            cache_control="public, max-age=0, stale-while-revalidate=30, must-revalidate",
            vary=("X-REMNANT-VARIANT",),
            etag_enabled=True,
        )
        transport = httpx.ASGITransport(app=lab.create_app())

        async with httpx.AsyncClient(transport=transport, base_url="http://origin.test") as client:
            async def sender(request):
                response = await client.request(
                    request.method,
                    request.path,
                    headers=dict(request.headers),
                    content=request.body,
                )
                return ProbeResponse(
                    response.status_code,
                    {name.lower(): value for name, value in response.headers.items()},
                    response.content,
                )

            result = await PairwiseInteractionExperimentRunner().run(
                ProbeRequest(
                    "GET",
                    "/resource/phase10-report",
                    headers=(("X-REMNANT-PRINCIPAL", "synthetic-probe"),),
                ),
                (
                    IdentityDimension(
                        "X-REMNANT-VARIANT",
                        IdentityDimensionLocation.HEADER,
                        "north",
                        "south",
                    ),
                    IdentityDimension(
                        "view",
                        IdentityDimensionLocation.QUERY,
                        "compact",
                        "full",
                    ),
                ),
                sender,
                probe_set_id="phase10-policy-integration",
                schedule_mode="phased",
            )

        assert result.valid
        assert len(result.observations) == 4
        assert all(item.phase_released for item in result.observations)
        assert len(lab.observations()) == 4
        assert all(item.response_status == 200 for item in result.observations)
        # The discovery fingerprint covers Cache-Control, ETag, Set-Cookie and Vary.
        assert all(item.fingerprint.selected_headers_sha256 for item in result.observations)

    asyncio.run(scenario())
