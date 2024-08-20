import httpx

async def send_command_to_esp(command: str):
    async with httpx.AsyncClient() as client:
        response = await client.post("http://192.168.1.6/api/control", json={"command": command})
        if response.status_code != 200:
            print(f"Failed to send command to ESP: {response.text}")
