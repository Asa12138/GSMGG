// Validation precedes the browser's form-encoded submission to Netlify Forms.
export default async function contact(request) {
  if (request.method !== 'POST') return new Response(null, {
    status: 405,
    headers: {
      Allow: 'POST'
    }
  });
  let data;
  try {
    const body = await request.text();
    if (body.length > 16000) return Response.json({
      error: 'Message too long'
    }, {
      status: 413
    });
    data = request.headers.get('content-type')?.includes('application/json') ? JSON.parse(body) : Object
      .fromEntries(new URLSearchParams(body));
  } catch {
    return Response.json({
      error: 'Invalid form'
    }, {
      status: 400
    });
  }
  if (data?.website) return Response.json({
    status: 'ignored'
  });
  const valid = (v, max) => typeof v === 'string' && v.trim().length > 0 && v.length <= max;
  if (!valid(data?.name, 120) || !valid(data?.email, 254) || !/^\S+@[^\s@]+\.[^\s@]+$/.test(data.email) || !
    valid(data?.message, 5000)) return Response.json({
    error: 'Check your name, email and message.'
  }, {
    status: 422
  });
  return Response.json({
    status: 'validated'
  });
}
