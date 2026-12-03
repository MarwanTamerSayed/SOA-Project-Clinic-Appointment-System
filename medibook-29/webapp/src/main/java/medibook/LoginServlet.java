package medibook;

import java.io.IOException;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * login.jsp - checks the email and password.
 * Calls the Patient Service: POST /api/patients/login
 * Keeps patient_id in the HttpSession.
 */
@WebServlet(name = "LoginServlet", urlPatterns = {"/login"})
public class LoginServlet extends HttpServlet 
{

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
            {
        if (request.getSession(false) != null && request.getSession(false).getAttribute("patient_id") != null) 
             {
             response.sendRedirect("index");
             return;
        }
        request.getRequestDispatcher("/login.jsp").forward(request, response);
    }

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
            {
        JsonObject body = new JsonObject();
        body.addProperty("email", request.getParameter("email"));
        body.addProperty("password", request.getParameter("password"));

        ApiClient.Reply reply = ApiClient.post(
                Config.patientUrl("/api/patients/login"), body.toString());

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

        JsonObject patient = JsonParser.parseString(reply.body).getAsJsonObject();
        HttpSession session = request.getSession();
        session.setAttribute("patient_id", patient.get("patient_id").getAsInt());
        session.setAttribute("patient_name", patient.get("name").getAsString());
        response.sendRedirect("index");
    }
}
