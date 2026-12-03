package medibook;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import com.google.gson.JsonParser;

/**
 * index.jsp - the list of doctors with an optional filter by specialty.
 * Calls the Doctor & Schedule Service: GET /api/doctors
 */
@WebServlet(name = "DoctorServlet", urlPatterns = {"/index", "/doctors"})
public class DoctorServlet extends HttpServlet 
{

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
            {
        if (request.getSession(false) == null || request.getSession(false).getAttribute("patient_id") == null) 
                {
            response.sendRedirect("login");
            return;
}

        String specialty = request.getParameter("specialty");
        String path = "/api/doctors";
        if (specialty != null && !specialty.trim().isEmpty()) 
        {
            path = path + "?specialty="
                    + URLEncoder.encode(specialty.trim(), StandardCharsets.UTF_8);
        }

        ApiClient.Reply reply = ApiClient.get(Config.doctorUrl(path));
        if (reply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (reply.status != 200) 
        {
            Web.showError(request, response, reply.status, Web.serviceMessage(reply.body));
            return;
        }

        request.setAttribute("doctors", JsonParser.parseString(reply.body));
        request.setAttribute("selectedSpecialty", specialty == null ? "" : specialty.trim());
        request.getRequestDispatcher("/index.jsp").forward(request, response);
    }
}
