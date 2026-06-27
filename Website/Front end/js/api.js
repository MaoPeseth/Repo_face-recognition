async function registerStudent(data) {
  const res = await fetch("/api/students", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(data)
  });

  return await res.json();
}