package medibook;

import java.io.IOException;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import com.google.gson.JsonObject;

/**
 * register.jsp - creates a patient account.
 * Calls the Patient Service: POST /api/patients/register
 */
@WebServlet(name = "RegisterServlet", urlPatterns = {"/register"})
public class RegisterServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
            {
        if (request.getSession(false) != null && request.getSession(false).getAttribute("patient_id") != null) 
            {
            response.sendRedirect("index");
            return;
        }
        request.getRequestDispatcher("/register.jsp").forward(request, response);
    }

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException 
            {
        JsonObject body = new JsonObject();
        body.addProperty("name", request.getParameter("name"));
        body.addProperty("email", request.getParameter("email"));
        body.addProperty("phone", request.getParameter("phone"));
        body.addProperty("password", request.getParameter("password"));
        String plan = request.getParameter("insurance_plan_code");
        if (plan != null && !plan.isEmpty()) 
        {
            body.addProperty("insurance_plan_code", plan);
        }

        ApiClient.Reply reply = ApiClient.post(
                Config.patientUrl("/api/patients/register"), body.toString());

        if (reply.failed) 
        {
            Web.showUnavailable(request, response);
            return;
        }
        if (reply.status == 201) 
        {
            response.sendRedirect("login?registered=1");
            return;
        }
        Web.showError(request, response, reply.status, Web.serviceMessage(reply.body));
    }
}
