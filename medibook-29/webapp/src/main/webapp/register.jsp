<%@ page contentType="text/html;charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="medibook.Config" %>
<%@ include file="/WEB-INF/esc.jspf" %>
<%
    if (session.getAttribute("patient_id") != null) {
        response.sendRedirect("index");
        return;
    }
    String registered = request.getParameter("registered");
%>
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title><%= esc(Config.clinicName()) %> - Register</title>
<link rel="stylesheet" href="style.css">
</head>
<body>

<h1>Create your account</h1>
<p class="muted"><%= esc(Config.clinicName()) %></p>

<% if ("1".equals(registered)) { %>
<p class="ok">Registration successful. Please log in.</p>
<% } %>

<form method="post" action="register">
    <label>Name
        <input type="text" name="name" required>
    </label>
    <label>Email
        <input type="email" name="email" required>
    </label>
    <label>Phone
        <input type="text" name="phone" placeholder="01xxxxxxxxx" required>
    </label>
    <label>Password
        <input type="password" name="password" required>
    </label>
    <label>Insurance plan
        <select name="insurance_plan_code">
            <option value="">No insurance</option>
            <option value="BASIC">BASIC - Basic Health (50%)</option>
            <option value="GOLD">GOLD - Gold Care (80%)</option>
            <option value="STAFF">STAFF - University Staff (100%)</option>
        </select>
    </label>
    <button type="submit">Register</button>
</form>

<p><a href="login">I already have an account - Log in</a></p>

</body>
</html>
