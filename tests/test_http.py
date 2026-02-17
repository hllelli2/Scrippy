from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
import pytest

from scrippy.httpUtils import http


@pytest.mark.asyncio
async def test_download_and_save_file_success(tmp_path):
    url = "http://example.com/file.txt"
    content = b"hello world"
    session = MagicMock(spec=aiohttp.ClientSession)
    resp = AsyncMock()
    resp.status = 200

    async def async_iter_chunked(_):
        yield content

    resp.content.iter_chunked = async_iter_chunked
    resp.__aenter__.return_value = resp
    session.get.return_value = resp

    with patch("pathlib.Path.open", MagicMock()) as mock_open:
        await http._download_and_save_file(session, url, tmp_path)
        session.get.assert_called_once_with(url, headers={})
        mock_open.assert_called_once()


@pytest.mark.asyncio
async def test_download_and_save_file_500(tmp_path):
    url = "http://example.com/file.txt"
    session = MagicMock(spec=aiohttp.ClientSession)
    resp = AsyncMock()
    resp.status = 500
    resp.__aenter__.return_value = resp
    session.get.return_value = resp
    status = await http._download_and_save_file(session, url, tmp_path)
    assert status == 500
