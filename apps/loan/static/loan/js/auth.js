async function fetchWithAuth(url, options = {}) {
  const access = localStorage.getItem('token');
  const refresh = localStorage.getItem('refresh');

  if (!access || !refresh) {
    alert("Please login again.");
    window.location.href = '/login/';
    return;
  }

  options.headers = {
    ...(options.headers || {}),
    'Authorization': 'Bearer ' + access,
    'Content-Type': 'application/json',
  };

  let res = await fetch(url, options);

  if (res.status === 401) {
    const refreshRes = await fetch('/api/token/refresh/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh: refresh })
    });

    if (refreshRes.ok) {
      const data = await refreshRes.json();
      localStorage.setItem('token', data.access);
      options.headers['Authorization'] = 'Bearer ' + data.access;
      res = await fetch(url, options);
    } else {
      alert("Session expired. Please login again.");
      localStorage.clear();
      window.location.href = '/login/';
      return;
    }
  }

  return res;
}
