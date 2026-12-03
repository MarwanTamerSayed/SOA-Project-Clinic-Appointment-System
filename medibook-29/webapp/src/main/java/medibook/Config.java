package medibook;

import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;

/**
 * Reads config.properties: the team parameters and the service URLs.
 * Nothing else in the web application hard-codes a URL (ground rule 6).
 */
public final class Config 
{

    private static final Properties PROPS = new Properties();

    static 
    {
        try (InputStream in = Config.class.getClassLoader().getResourceAsStream("config.properties")) 
        {
            if (in == null) 
            {
                throw new IOException("config.properties was not found on the classpath");
            }
            PROPS.load(in);
        } 
        catch (IOException e) 
        {
            throw new ExceptionInInitializerError(e);
        }
    }

    private Config() 
    {
    }

    public static String get(String key) 
    {
        return PROPS.getProperty(key);
    }

    public static String clinicName() 
    {
        return get("clinic.name");
    }

    public static String appointmentUrl(String path) 
    {
        return get("appointment.service.url") + path;
    }

    public static String doctorUrl(String path) 
    {
        return get("doctor.service.url") + path;
    }

    public static String billingUrl(String path) 
    {
        return get("billing.service.url") + path;
    }

    public static String patientUrl(String path) 
    {
        return get("patient.service.url") + path;
    }

    public static String notificationUrl(String path) 
    {
        return get("notification.service.url") + path;
    }
}
